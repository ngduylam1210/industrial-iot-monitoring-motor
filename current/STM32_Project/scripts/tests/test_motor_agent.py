import csv
import importlib.util
import io
from pathlib import Path

import serial


path = Path(__file__).resolve().parents[1] / "motor_agent.py"
spec = importlib.util.spec_from_file_location("motor_agent", path)
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)

OFF = "@STATE v=1 seq=0 ml=0 motor=1 fault=0 pwm=100 dir=1 retry=0 out=100"
ON = "@STATE v=1 seq=1 ml=1 motor=1 fault=0 pwm=100 dir=1 retry=0 out=100"


def test_last_valid_sample_timestamp_survives_stale_fault_and_disconnect():
    monitor, _ = monitor_with_model()
    assert monitor.snapshot()["last_sample_at"] is None
    monitor.ingest(OFF, 0)
    row = monitor.ingest("100,12000,200,2400,-89", 0.1)
    timestamp = row["received_at"]
    assert monitor.snapshot()["last_sample_at"] == timestamp
    monitor.expire_samples(1.0)
    assert monitor.snapshot()["latest"] is None
    monitor.ingest("200,ERR,ERR,ERR,0", 1.1)
    monitor.set_link("Disconnected", None, "USB removed")
    assert monitor.snapshot()["last_sample_at"] == timestamp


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
    assert list(frames.feed((ON[13:] + "\r\n100,1,2,3,4\n").encode())) == [ON, "100,1,2,3,4"]
    assert list(frames.feed(b"x" * 300 + b"\n200,1,2,3,4\n")) == ["", "200,1,2,3,4"]
    monitor, calls = monitor_with_model()
    monitor.ingest(ON, 0)
    for line in ("100,12000,600,7200", "100,NaN,600,7200,90", "100,12000,600,7200,90,3"):
        assert monitor.ingest(line, 0)["decision_function"] is None
    assert not calls


def test_live_history_retains_a_minute_and_resets_on_reconnect():
    monitor, _ = monitor_with_model()
    monitor.ingest(OFF, 0)
    for index in range(650):
        monitor.ingest(f"{index * 100},12000,200,2400,140", index / 10)
    history = monitor.snapshot()["history"]
    assert len(history) == 600
    assert history[0]["ms"] == 5000 and history[-1]["ms"] == 64900
    monitor.set_link("Reconnecting", "COM8", "unplugged")
    monitor.ingest(OFF, 66)
    assert monitor.snapshot()["history"] == []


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


def test_agent_resubscribes_without_signaling_unconfirmed_anomaly_or_ml_off(monkeypatch):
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


def test_ai_signal_confirmation_reassertion_and_recovery():
    monitor, _ = monitor_with_model()
    monitor.ingest(ON, 0)
    written = []

    class Stream:
        def write(self, value):
            written.append(value)
            return len(value)

    stream = Stream()
    command = None
    for index in range(22):
        row = monitor.ingest(f"{100 * (index + 1)},12000,600,7200,89", index / 10)
        command = agent.send_ai_signal(stream, row, command)
        assert written == [b"A\n"] * max(0, index - 19)
    # A display reset must not emit N or clear a sent request.
    monitor.reset_alarm()
    row = monitor.ingest("2300,12000,600,7200,89", 2.2)
    command = agent.send_ai_signal(stream, row, command)
    assert command == b"A\n" and written == [b"A\n", b"A\n"]
    row = monitor.ingest("2400,12000,200,2400,140", 2.3)
    command = agent.send_ai_signal(stream, row, command)
    row = monitor.ingest("2500,12000,200,2400,140", 2.4)
    command = agent.send_ai_signal(stream, row, command)
    assert command == b"N\n" and written == [b"A\n", b"A\n", b"N\n"]


def test_ai_signal_never_clears_on_fault_gap_ml_off_or_model_error():
    monitor, _ = monitor_with_model()
    monitor.ingest(ON, 0)

    class Stream:
        def write(self, _):
            raise AssertionError("Unsafe clear or premature alarm")

    stream = Stream()
    for line, now in [("100,ERR,ERR,ERR,0", 0.1),
                      ("200,12000,600,7200,89", 0.2),
                      ("900,12000,600,7200,89", 0.9)]:
        row = monitor.ingest(line, now)
        assert agent.send_ai_signal(stream, row, b"A\n") == b"A\n"
    monitor.ingest(OFF, 1.0)
    row = monitor.ingest("1000,12000,200,2400,140", 1.0)
    assert agent.send_ai_signal(stream, row, b"A\n") == b"A\n"
    monitor.ingest(ON, 1.1)

    def fail(_):
        raise RuntimeError("model unavailable")

    monitor.bundle = None
    monitor.load_model = fail
    row = monitor.ingest("1100,12000,200,2400,140", 1.1)
    assert row["error"]
    assert agent.send_ai_signal(stream, row, b"A\n") == b"A\n"


def test_serial_loop_sends_confirmed_alarm_and_recovery(monkeypatch):
    monitor, _ = monitor_with_model()
    written = []
    monkeypatch.setattr(agent, "find_port", lambda *_: ("COM8", ""))
    ticks = iter([0.0] + [index / 10 for index in range(24)])
    monkeypatch.setattr(agent.time, "monotonic", lambda: next(ticks))

    class Stop:
        done = False

        def is_set(self):
            return self.done

        def wait(self, _):
            self.done = True

    class Stream:
        in_waiting = 128

        def __init__(self):
            self.chunks = iter([
                (ON + f"\n{100 * (i + 1)},12000,{600 if i < 22 else 200},2400,89\n").encode()
                for i in range(24)
            ])

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def reset_input_buffer(self):
            pass

        def write(self, value):
            written.append(value)
            return len(value)

        def read(self, _):
            chunk = next(self.chunks, None)
            if chunk is None:
                raise serial.SerialException("unplugged")
            return chunk

    monkeypatch.setattr(agent.serial, "Serial", lambda *_args, **_kw: Stream())
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=agent.FIELDS)
    agent.serial_loop(monitor, None, None, Stop(), writer, output)
    assert written.count(b"Q\n") == 3
    assert [value for value in written if value != b"Q\n"] == [b"A\n", b"A\n", b"N\n"]


def test_short_command_write_is_a_serial_failure():
    class Stream:
        def write(self, _):
            return 1

    import pytest
    row = dict(quality="OK", ml_enabled=True, error=None, alarm="ANOMALY", anomaly_seconds=2.0)
    with pytest.raises(serial.SerialException, match="Incomplete"):
        agent.send_ai_signal(Stream(), row, None)


def test_75_percent_scores_immediately_using_original_model_decision():
    monitor, calls = monitor_with_model()
    monitor.ingest(ON.replace("pwm=100", "pwm=75").replace("out=100", "out=75"), 0)
    row = monitor.ingest("100,12000,600,7200,89", 0.1)
    assert row["alarm"] == "ANOMALY" and row["decision_function"] == -0.2
    assert row["pwm"] == row["output_pwm"] == 75
    row = monitor.ingest("200,12000,200,2400,140", 0.2)
    assert row["alarm"] == "NORMAL" and row["decision_function"] == 0.2
    assert calls == ["load", "score", "score"]


def test_pwm_changes_do_not_add_settling_or_change_original_confirmation():
    monitor, _ = monitor_with_model()
    monitor.ingest(ON, 0)
    for index in range(22):
        if index == 10:
            monitor.ingest(ON.replace("pwm=100", "pwm=75").replace("out=100", "out=75"), index / 10)
        row = monitor.ingest(f"{100 * (index + 1)},12000,600,7200,89", index / 10)
        assert row["alarm"] == "ANOMALY" and row["decision_function"] is not None
    assert monitor.snapshot()["confirmed"] and row["consecutive"] == 22


def test_original_scoring_works_without_pwm_metadata():
    monitor, calls = monitor_with_model()
    monitor.ingest("@STATE v=1 seq=1 ml=1 motor=1 fault=0", 0)
    row = monitor.ingest("100,12000,600,7200,89", 0.1)
    assert row["alarm"] == "ANOMALY" and calls == ["load", "score"]


def test_removed_web_ml_stays_disabled_even_for_old_firmware_capability():
    import time
    monitor, _ = monitor_with_model()
    monitor.ingest(ON, time.monotonic())
    assert not monitor.snapshot()["ml_control_supported"]
    monitor.ingest(ON + " mlctl=1", time.monotonic())
    assert not monitor.snapshot()["ml_control_supported"]
    monitor.last_state -= 4
    assert not monitor.snapshot()["ml_control_supported"]


def test_full_duty_retry_can_send_valid_normal_within_existing_1_5_second_window():
    monitor, _ = monitor_with_model()
    monitor.ingest(ON.replace("motor=1", "motor=0").replace("retry=0", "retry=1").replace("out=100", "out=0"), 0)
    monitor.ingest(ON.replace("retry=0", "retry=2"), 2)
    row = monitor.ingest("100,12000,200,2400,140", 2.1)
    assert row["alarm"] == "NORMAL"

    class Stream:
        def write(self, value):
            assert value == b"N\n"
            return len(value)

    assert agent.send_ai_signal(Stream(), row, b"A\n") == b"N\n"


def test_reported_75_percent_sample_reproduces_registered_model_domain_mismatch():
    model, scaler = agent.load_model_and_scaler(agent.DEFAULT_PROFILE)
    scores = model.decision_function(scaler.transform([[12152, 53, 646, 92], [12152, 53, 648, 92]]))
    assert all(score < agent.DEFAULT_PROFILE["decision_threshold"] for score in scores)
    monitor = agent.Monitor(load_model=lambda _: (model, scaler))
    monitor.ingest(ON.replace("pwm=100", "pwm=75").replace("out=100", "out=75"), 0)
    row = monitor.ingest("100,12152,53,648,92", 0.1)
    assert row["alarm"] == "ANOMALY" and row["decision_function"] == float(scores[1])
