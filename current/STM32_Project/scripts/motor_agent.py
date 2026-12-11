"""Local USB CDC telemetry and inference. PB13 is the ML mode authority."""
from __future__ import annotations

import argparse
from collections import deque
import csv
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
from threading import Event, Lock, Thread
import time

import serial
from serial.tools import list_ports

sys.path.insert(0, str(Path(__file__).resolve().parent / "realtime"))
from realtime_inference import DEFAULT_PROFILE, load_model_and_scaler, parse_telemetry_line


LOG_DIR = Path(__file__).resolve().parents[1] / "reports" / "live_monitor"
STATE = re.compile(r"@STATE v=1 seq=([0-9]{1,10}) ml=([01]) motor=([01]) fault=([0-4])")
STATE_TIMEOUT = 3.5
SAMPLE_GAP = 0.5
ALARM_SECONDS = 2.0
FIELDS = (
    "received_at", "session", "ms", "mV", "mA", "mW", "rpm", "ml_enabled",
    "decision_function", "threshold", "consecutive", "anomaly_seconds", "alarm", "quality", "error",
)


class LineBuffer:
    def __init__(self) -> None:
        self.pending = bytearray()
        self.discard = False

    def feed(self, chunk: bytes):
        """Return complete lines. An oversized frame becomes one invalid sample."""
        for byte in chunk:
            if byte == 10:
                line = "" if self.discard else self.pending.decode("ascii", errors="replace").rstrip("\r")
                self.pending.clear()
                self.discard = False
                yield line
            elif not self.discard:
                if len(self.pending) < 192:
                    self.pending.append(byte)
                else:
                    self.discard = True
                    self.pending.clear()


class Monitor:
    def __init__(self, profile=DEFAULT_PROFILE, load_model=load_model_and_scaler) -> None:
        self.profile = profile
        self.load_model = load_model
        self.bundle = None
        self.retry_model_at = 0.0
        self.lock = Lock()
        self.history: deque[dict] = deque(maxlen=120)
        self.connection = "Disconnected"
        self.port = None
        self.connection_detail = "Chờ USB CDC"
        self.session = 0
        self.last_state = None
        self.ml_enabled = None
        self.motor_running = None
        self.fault = None
        self.quality = "NO_DATA"
        self.latest = None
        self.last_valid = None
        self.last_device_ms = None
        self.model_error = None
        self._reset_alarm()

    def _reset_alarm(self) -> None:
        self.anomaly_start = None
        self.decision = None
        self.consecutive = 0
        self.duration = 0.0
        self.alarm = None if self.ml_enabled else "ML_OFF"

    def reset_alarm(self) -> None:
        with self.lock:
            self._reset_alarm()

    def set_link(self, status: str, port: str | None, detail: str) -> None:
        with self.lock:
            self.connection, self.port, self.connection_detail = status, port, detail
            self.last_state = self.last_valid = self.last_device_ms = None
            self.ml_enabled = self.motor_running = self.fault = None
            self.latest = None
            self.quality = "NO_DATA"
            self.model_error = None
            self.retry_model_at = 0.0
            self._reset_alarm()

    def _accept_state(self, state: re.Match, now: float) -> None:
        if self.connection != "Connected":
            self.session += 1
            self.history.clear()
            self.latest = None
            self.quality = "NO_DATA"
        enabled = state[2] == "1"
        if self.ml_enabled != enabled or self.motor_running != (state[3] == "1") or self.fault != int(state[4]):
            self.ml_enabled = enabled
            self._reset_alarm()
            self.model_error = None
            self.retry_model_at = 0.0
        self.motor_running, self.fault = state[3] == "1", int(state[4])
        self.last_state = now
        self.connection, self.connection_detail = "Connected", "USB CDC · protocol v1"

    def _score(self, sample: dict, now: float) -> None:
        values = [[sample[key] for key in self.profile["features"]]]
        try:
            if self.bundle is None:
                if now < self.retry_model_at:
                    return
                self.bundle = self.load_model(self.profile)
            model, scaler = self.bundle
            self.decision = float(model.decision_function(scaler.transform(values))[0])
        except Exception as exc:
            self._reset_alarm()
            self.model_error = str(exc)
            self.bundle = None
            self.retry_model_at = now + 3.0
            return
        self.model_error = None
        if self.decision < self.profile["decision_threshold"]:
            if self.anomaly_start is None:
                self.anomaly_start = now
            self.consecutive += 1
            self.duration = now - self.anomaly_start
            self.alarm = "ANOMALY"
        else:
            self.anomaly_start = None
            self.consecutive = 0
            self.duration = 0.0
            self.alarm = "NORMAL"

    def ingest(self, line: str, now: float) -> dict | None:
        with self.lock:
            if state := STATE.fullmatch(line):
                self._accept_state(state, now)
                return None
            if line.startswith("@STATE"):
                self.ml_enabled = None
                self.latest = None
                self.quality = "INVALID_STATE"
                self._reset_alarm()
                return self._record(None)

            valid, sample, error, _ = parse_telemetry_line(line)
            if line.count(",") != 4 or not valid or not 0 <= sample["ms"] <= 0xFFFFFFFF:
                self.latest = None
                self.quality = ("DEVICE_FAULT" if line.startswith("[FAULT]")
                                else error or "INVALID_FRAME")
                self._reset_alarm()
                return self._record(None)

            if self.last_valid is not None:
                device_gap = (sample["ms"] - self.last_device_ms) & 0xFFFFFFFF
                if now - self.last_valid >= SAMPLE_GAP or not 0 < device_gap <= SAMPLE_GAP * 1000:
                    self._reset_alarm()
            self.last_valid, self.last_device_ms = now, sample["ms"]
            self.quality = "OK"
            if self.ml_enabled and self.connection == "Connected":
                self._score(sample, now)
            else:
                self._reset_alarm()
            row = self._record(sample)
            self.latest = row
            self.history.append(row)
            return row

    def _record(self, sample: dict | None) -> dict:
        return {
            "received_at": datetime.now().astimezone().isoformat(timespec="milliseconds"),
            "session": self.session, **(sample or {}),
            "ml_enabled": self.ml_enabled, "decision_function": self.decision,
            "threshold": self.profile["decision_threshold"], "consecutive": self.consecutive,
            "anomaly_seconds": self.duration, "alarm": self.alarm,
            "quality": self.quality, "error": self.model_error,
        }

    def expire_samples(self, now: float) -> None:
        with self.lock:
            if self.quality == "OK" and self.last_valid is not None and now - self.last_valid >= SAMPLE_GAP:
                self.latest = None
                self.quality = "STALE"
                self._reset_alarm()

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "connection": self.connection, "port": self.port, "detail": self.connection_detail,
                "ml_enabled": self.ml_enabled, "motor_running": self.motor_running, "fault": self.fault,
                "latest": self.latest, "quality": self.quality, "history": list(self.history),
                "model": self.profile["model_id"], "threshold": self.profile["decision_threshold"],
                "decision_function": self.decision, "alarm": self.alarm,
                "consecutive": self.consecutive, "anomaly_seconds": self.duration,
                "confirmed": self.duration >= ALARM_SECONDS, "model_error": self.model_error,
            }


def find_port(explicit: str | None, usb_serial: str | None) -> tuple[str | None, str]:
    if explicit:
        return explicit, ""
    matches = [p.device for p in list_ports.comports()
               if (p.vid, p.pid) == (0x0483, 0x5740)
               and (usb_serial is None or p.serial_number == usb_serial)]
    if len(matches) == 1:
        return matches[0], ""
    return None, ("Có nhiều STM32 CDC. Chọn --port hoặc --usb-serial."
                  if matches else "Chờ STM32 USB CDC 0483:5740")


def serial_loop(monitor: Monitor, port: str | None, usb_serial: str | None, stop, writer, log) -> None:
    attempted = False
    while not stop.is_set():
        try:
            target, detail = find_port(port, usb_serial)
        except OSError as exc:
            target, detail = None, str(exc)
        if target is None:
            waiting = "Reconnecting" if attempted else "Disconnected"
            monitor.set_link(waiting, monitor.port, detail)
        else:
            attempted = True
            monitor.set_link("Reconnecting", target, "Đang đồng bộ PB13")
            try:
                with serial.Serial(target, 115200, timeout=0.10, write_timeout=0.5) as stream:
                    stream.reset_input_buffer()
                    stream.write(b"Q\n")
                    opened_at = time.monotonic()
                    buffer = LineBuffer()
                    while not stop.is_set():
                        chunk = stream.read(min(stream.in_waiting or 1, 1024))
                        now = time.monotonic()
                        monitor.expire_samples(now)
                        for line in buffer.feed(chunk):
                            record = monitor.ingest(line, now)
                            if record is not None:
                                writer.writerow(record)
                                log.flush()
                        seen_at = monitor.last_state if monitor.last_state is not None else opened_at
                        if now - seen_at > STATE_TIMEOUT:
                            raise serial.SerialException("Không nhận được @STATE. Kiểm tra firmware CDC v1.")
            except (serial.SerialException, OSError) as exc:
                monitor.set_link("Reconnecting", target, str(exc))
        stop.wait(1.0)


def http_handler(monitor: Monitor):
    class Handler(BaseHTTPRequestHandler):
        def respond(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path != "/api/motor/live":
                self.respond(404, {"error": "Unknown endpoint"})
                return
            self.respond(200, monitor.snapshot())

        def do_POST(self) -> None:
            if self.path != "/api/motor/reset-alarm":
                self.respond(404, {"error": "Unknown endpoint"})
                return
            if self.headers.get("X-Motor-Agent") != "1":
                self.respond(403, {"error": "Missing local dashboard header"})
                return
            monitor.reset_alarm()
            self.respond(200, monitor.snapshot())

        def log_message(self, *_args) -> None:
            pass

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    usb = parser.add_mutually_exclusive_group()
    usb.add_argument("--port", help="Ghim cổng COM, ví dụ COM8")
    usb.add_argument("--usb-serial", help="Chọn đúng bo nếu có nhiều USB CDC")
    args = parser.parse_args()
    monitor = Monitor()
    stop = Event()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logfile = LOG_DIR / f"telemetry_{datetime.now():%Y%m%d_%H%M%S_%f}.csv"
    with ThreadingHTTPServer(("127.0.0.1", 8765), http_handler(monitor)) as server, \
         logfile.open("x", newline="", encoding="utf-8") as log:
        writer = csv.DictWriter(log, fieldnames=FIELDS)
        writer.writeheader()
        log.flush()
        worker = Thread(target=serial_loop, args=(monitor, args.port, args.usb_serial, stop, writer, log))
        worker.start()
        print(f"Motor agent: http://127.0.0.1:8765/api/motor/live\nLog: {logfile}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()
            worker.join()


if __name__ == "__main__":
    main()
