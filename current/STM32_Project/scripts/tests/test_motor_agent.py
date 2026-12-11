import csv
import importlib.util
import io
from pathlib import Path

import serial


path = Path(__file__).resolve().parents[1] / "motor_agent.py"
spec = importlib.util.spec_from_file_location("motor_agent", path)
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)

OFF = "@STATE v=1 seq=0 ml=0 motor=1 fault=0"
ON = "@STATE v=1 seq=1 ml=1 motor=1 fault=0"


def monitor_with_model():
    calls = []

    class Model:
        def decision_function(self, values):
            calls.append("score")
            return [-0.2 if values[0][1] > 500 else 0.2]

    class Scaler:
        def transform(self, values):
            return values

    def load(_profile):
        calls.append("load")
        return Model(), Scaler()

    return agent.Monitor(load_model=load), calls


def test_off_logs_without_scoring_and_toggle_reuses_bundle():
    monitor, calls = monitor_with_model()
    monitor.set_link("Reconnecting", "COM8", "sync")
    assert monitor.ingest("100,12000,600,7200,89", 0)["alarm"] == "ML_OFF"
    monitor.ingest(OFF, 0.1)
    assert monitor.snapshot()["connection"] == "Connected"
    row = monitor.ingest("200,12000,600,7200,89", 0.2)
    assert row["alarm"] == "ML_OFF" and row["decision_function"] is None and not calls
    monitor.ingest(ON, 0.3)
    assert monitor.ingest("300,12000,600,7200,89", 0.3)["alarm"] == "ANOMALY"
    assert monitor.ingest("400,12000,200,2400,140", 0.4)["alarm"] == "NORMAL"
    monitor.ingest(OFF, 0.5)
    assert monitor.ingest("500,12000,600,7200,89", 0.5)["alarm"] == "ML_OFF"
    monitor.ingest(ON, 0.6)
    assert monitor.ingest("600,12000,600,7200,89", 0.6)["consecutive"] == 1
    assert calls == ["load", "score", "score", "score"]


def test_continuity_resets_for_fault_gap_disconnect_and_web_reset():
    monitor, _ = monitor_with_model()
    monitor.ingest(ON, 0)
    for index in range(22):
        monitor.ingest(f"{100 * (index + 1)},12000,600,7200,89", index / 10)
    assert monitor.snapshot()["confirmed"]
    assert monitor.ingest("2300,ERR,ERR,ERR,0", 2.2)["quality"] == "SENSOR_FAULT"
    assert not monitor.snapshot()["confirmed"] and monitor.snapshot()["latest"] is None
    assert monitor.ingest("2400,12000,600,7200,89", 2.3)["consecutive"] == 1
    assert monitor.ingest("3900,12000,600,7200,89", 2.4)["consecutive"] == 1
    monitor.expire_samples(3.0)
    assert monitor.snapshot()["quality"] == "STALE" and monitor.snapshot()["consecutive"] == 0
    monitor.ingest("4000,12000,600,7200,89", 3.1)
    monitor.reset_alarm()
    assert monitor.snapshot()["consecutive"] == 0
    monitor.set_link("Reconnecting", "COM14", "unplugged")
    assert monitor.snapshot()["ml_enabled"] is None
    assert monitor.ingest("100,12000,600,7200,89", 3.2)["alarm"] == "ML_OFF"
    monitor.ingest(OFF, 3.3)
    assert monitor.snapshot()["history"] == []


def test_chunked_frames_and_malformed_sample():
    frames = agent.LineBuffer()
    assert list(frames.feed(b"@STATE v=1 se")) == []
    assert list(frames.feed(b"q=1 ml=1 motor=1 fault=0\r\n100,1,2,3,4\n")) == [ON, "100,1,2,3,4"]
    assert list(frames.feed(b"x" * 300 + b"\n200,1,2,3,4\n")) == ["", "200,1,2,3,4"]
    monitor, calls = monitor_with_model()
    monitor.ingest(ON, 0)
    for line in ("100,12000,600,7200", "100,NaN,600,7200,90", "100,12000,600,7200,90,3"):
        assert monitor.ingest(line, 0)["decision_function"] is None
    assert not calls


def test_registered_model_only_loads_when_ml_is_enabled():
    monitor = agent.Monitor()
    monitor.ingest(OFF, 0)
    assert monitor.ingest("2100,12040,321,3865,117", 0.1)["decision_function"] is None
    assert monitor.bundle is None
    monitor.ingest(ON, 0.2)
    row = monitor.ingest("2200,12040,321,3865,117", 0.3)
    assert isinstance(row["decision_function"], float) and row["error"] is None
    assert row["threshold"] == agent.DEFAULT_PROFILE["decision_threshold"]


def test_bad_state_pauses_scoring_until_new_snapshot():
    monitor, calls = monitor_with_model()
    monitor.ingest(ON, 0)
    monitor.ingest("100,12000,600,7200,90", 0.1)
    assert monitor.ingest("@STATE v=9 ml=0", 0.2)["quality"] == "INVALID_STATE"
    assert monitor.ingest("200,12000,600,7200,90", 0.3)["alarm"] == "ML_OFF"
    monitor.ingest(ON, 0.4)
    assert monitor.ingest("300,12000,600,7200,90", 0.5)["consecutive"] == 1
    assert calls == ["load", "score", "score"]


def test_agent_resubscribes_after_unplug_and_does_not_write_motor_commands(monkeypatch):
    monitor, calls = monitor_with_model()
    ports = iter([("COM8", ""), ("COM14", "")])
    monkeypatch.setattr(agent, "find_port", lambda *_: next(ports))

    class Stop:
        attempts = 0

        def is_set(self):
            return self.attempts == 2

        def wait(self, _):
            self.attempts += 1

    written = []

    class Stream:
        in_waiting = 128

        def __init__(self, mode):
            self.chunks = iter([(mode + "\n100,12000,600,7200,90\n").encode()])

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def reset_input_buffer(self):
            pass

        def write(self, value):
            written.append(value)

        def read(self, _):
            chunk = next(self.chunks, None)
            if chunk is None:
                raise serial.SerialException("unplugged")
            return chunk

    monkeypatch.setattr(agent.serial, "Serial", lambda port, *_args, **_kw: Stream(ON if port == "COM8" else OFF))
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=agent.FIELDS)
    writer.writeheader()
    agent.serial_loop(monitor, None, None, Stop(), writer, output)
    output.seek(0)
    assert [row["alarm"] for row in csv.DictReader(output)] == ["ANOMALY", "ML_OFF"]
    assert calls == ["load", "score"] and written == [b"Q\n", b"Q\n"]
    assert monitor.snapshot()["port"] == "COM14"
