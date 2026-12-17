"""Web auth, static serving, and command ordering without a real USB device."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
import time

import pytest
from test_motor_agent import agent, monitor_with_model
from motor_web import Commands, CommandError, WebAccess
from motor_auth import Accounts, DEFAULT_PASSWORD

CONTROL = "@STATE v=1 seq=2 ml=0 motor=0 fault=0 pwm=75 dir=1 retry=0 out=0"


def snapshot():
    monitor, _ = monitor_with_model()
    monitor.ingest(CONTROL, time.monotonic())
    return monitor.snapshot()


def test_capability_requires_fresh_extended_state():
    monitor, _ = monitor_with_model()
    monitor.ingest(CONTROL, time.monotonic())
    assert monitor.snapshot()["control_supported"]
    assert monitor.snapshot()["pwm"] == 75
    monitor.last_state -= 4
    assert not monitor.snapshot()["control_supported"]
    monitor.ingest("@STATE v=1 seq=3 ml=0 motor=0 fault=0", time.monotonic())
    assert not monitor.snapshot()["control_supported"]


@pytest.mark.parametrize("command", [None, [], {"type": "pwm", "value": True},
    {"type": "pwm", "value": 101}, {"type": "pwm", "value": 1.5}, {"type": "direction", "value": "x"}])
def test_invalid_commands_do_not_reach_usb(command):
    with pytest.raises(CommandError) as error:
        Commands().submit(command, snapshot())
    assert error.value.status == 400


def test_fault_interlocks():
    state = snapshot()
    for change, command in [({"fault": 4}, {"type": "run"}),
                             ({"retry_state": 1}, {"type": "run"}),
                             ({"control_supported": False}, {"type": "run"})]:
        with pytest.raises(CommandError) as error:
            Commands().submit(command, {**state, **change})
        assert error.value.status == 409


@pytest.mark.parametrize("command", [{"type": "run"}, {"type": "pwm", "value": 75}])
def test_old_reverse_readback_cannot_start_or_increase_drive(command):
    commands = Commands()
    with pytest.raises(CommandError) as error:
        commands.submit(command, {**snapshot(), "direction": "ccw"})
    assert error.value.status == 409 and commands.pending is None


class Stream:
    def __init__(self):
        self.written = []

    def write(self, value):
        self.written.append(value)
        return len(value)


def wait_pending(commands):
    deadline = time.monotonic() + 1
    while not commands.pending and time.monotonic() < deadline:
        time.sleep(0.001)
    assert commands.pending
    return commands.pending["id"]


@pytest.mark.parametrize("value", [0, 75, 100])
def test_no_success_before_matching_ack_and_no_resend(value):
    commands, stream = Commands(), Stream()
    with ThreadPoolExecutor() as pool:
        result = pool.submit(commands.submit, {"type": "pwm", "value": value}, snapshot())
        identifier = wait_pending(commands)
        commands.write_next(stream)
        commands.write_next(stream)
        assert stream.written == [f"M{identifier} PWM {value}\n".encode()]
        commands.ack(identifier + 1, True)
        assert not result.done()
        commands.ack(identifier, True)
        assert result.result(timeout=1)["accepted"]


def test_stop_cancels_queued_start_and_disconnect_cancels_stop():
    commands, stream = Commands(), Stream()
    with ThreadPoolExecutor() as pool:
        start = pool.submit(commands.submit, {"type": "run"}, snapshot())
        old = wait_pending(commands)
        stop = pool.submit(commands.submit, {"type": "halt"}, snapshot())
        with pytest.raises(CommandError, match="hủy"):
            start.result(timeout=1)
        identifier = wait_pending(commands)
        assert identifier != old
        commands.write_next(stream)
        assert stream.written == [f"M{identifier} HALT\n".encode()]
        commands.disconnect()
        with pytest.raises(CommandError, match="Mất USB"):
            stop.result(timeout=1)
        commands.write_next(stream)
        assert len(stream.written) == 1


def test_expired_queued_command_is_not_written():
    commands, stream = Commands(), Stream()
    with ThreadPoolExecutor() as pool:
        result = pool.submit(commands.submit, {"type": "run"}, snapshot())
        wait_pending(commands)
        commands.pending["deadline"] = 0
        commands.write_next(stream)
        assert not stream.written
        commands.disconnect()
        with pytest.raises(CommandError):
            result.result(timeout=1)


@pytest.mark.parametrize("command", [
    {"type": "direction", "value": "cw"}, {"type": "direction", "value": "ccw"},
    {"type": "ml", "value": True}, {"type": "ml", "value": False},
] + [{"type": "pwm", "value": value} for value in range(101) if value not in (0, 75, 100)])
def test_removed_controls_never_reach_usb(command):
    commands = Commands()
    with pytest.raises(CommandError) as error:
        commands.submit(command, {**snapshot(), "ml_control_supported": True})
    assert error.value.status == 400
    assert commands.pending is None


def test_http_auth_cookie_csrf_and_static_traversal():
    tmp_path = Path(__file__).resolve().parents[3] / "dashboard/.verification/http-static-test"
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "index.html").write_text("Motor dashboard", encoding="utf-8")
    monitor, _ = monitor_with_model()
    accounts = Accounts(":memory:")
    token, _ = accounts.login("admin", DEFAULT_PASSWORD, "test")
    accounts.change_password(token, DEFAULT_PASSWORD, "ChangedAdmin!2026")
    access = WebAccess(dist=tmp_path, secure_cookie=True, accounts=accounts)
    with ThreadingHTTPServer(("127.0.0.1", 0), agent.http_handler(monitor, access)) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        connection = HTTPConnection(*server.server_address, timeout=3)

        def request(method, path, payload=None, headers=None):
            connection.request(method, path, json.dumps(payload) if payload is not None else None, headers or {})
            response = connection.getresponse()
            body = response.read()
            return response, body

        try:
            response, body = request("GET", "/")
            assert response.status == 302 and response.getheader("Location") == "/iot-monitoring/"
            assert request("GET", "/iot-monitoring/")[1] == b"Motor dashboard"
            assert request("GET", "/iot-monitoring/%2e%2e/project_state.yaml")[0].status == 404
            assert request("GET", "/api/motor/live")[0].status == 401
            assert request("POST", "/api/motor/reset-alarm")[0].status == 403
            headers = {"X-Motor-Agent": "1", "Content-Type": "application/json"}
            assert request("POST", "/api/motor/login", {"username": "admin", "password": "wrong"}, headers)[0].status == 401
            response, _ = request("POST", "/api/motor/login", {"username": "admin", "password": "ChangedAdmin!2026"}, headers)
            cookie = response.getheader("Set-Cookie")
            assert response.status == 200 and all(word in cookie for word in ("HttpOnly", "SameSite=Strict", "Secure"))
            headers["Cookie"] = cookie.split(";")[0]
            assert request("GET", "/api/motor/live", headers=headers)[0].status == 200
            response, audit_body = request("GET", "/api/admin/audit", headers=headers)
            assert response.status == 200
            assert "ChangedAdmin!2026" not in audit_body.decode()
            assert "password" not in audit_body.decode()
            assert any(row["result"] == "Denied" for row in json.loads(audit_body)["events"])
            assert request("GET", "/%2e%2e/project_state.yaml")[0].status == 404
            assert request("POST", "/api/motor/command", {"type": "run"}, headers)[0].status == 409
        finally:
            connection.close()
            server.shutdown()
            worker.join()


def test_built_iot_application_and_all_assets_are_served_under_base():
    import re
    dist = Path(__file__).resolve().parents[3] / "dashboard/dist"
    assert (dist / "index.html").is_file(), "Run npm.cmd run build before integration tests"
    monitor, _ = monitor_with_model()
    access = WebAccess(dist=dist, accounts=Accounts(":memory:"))
    with ThreadingHTTPServer(("127.0.0.1", 0), agent.http_handler(monitor, access)) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        connection = HTTPConnection(*server.server_address, timeout=3)
        def get(path):
            connection.request("GET", path)
            response = connection.getresponse()
            body = response.read()
            return response, body
        try:
            for path in ("/", "/iot-monitoring"):
                response, _ = get(path + "?admin=1")
                assert response.status == 302
                assert response.getheader("Location") == "/iot-monitoring/?admin=1"
            response, body = get("/iot-monitoring/")
            assert response.status == 200 and b"<title>IoT Monitoring</title>" in body
            resources = re.findall(r'(?:src|href)="(/iot-monitoring/[^" ]+)"', body.decode())
            assert len(resources) >= 4
            for resource in resources:
                assert get(resource)[0].status == 200, resource
            manifest = json.loads(get("/iot-monitoring/manifest.webmanifest")[1])
            assert manifest["name"] == "IoT Monitoring"
            assert manifest["start_url"] == "/iot-monitoring/"
            assert get("/api/auth/session")[0].status == 401
            assert get("/api/admin/audit")[0].status == 401
            for path in ("/iot-monitoring/%2e%2e/index.html", "/iot-monitoring/%2findex.html", "/assets/missing.js"):
                assert get(path)[0].status == 404
        finally:
            connection.close()
            server.shutdown()
            worker.join()
