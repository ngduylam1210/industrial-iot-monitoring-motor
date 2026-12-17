"""Kiểm tra phân quyền tại HTTP và trước khi ghi USB; không mở cổng COM."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from threading import Thread
import time

import pytest
from test_motor_agent import agent, monitor_with_model
from test_motor_web import Stream, snapshot, wait_pending
from motor_auth import Accounts, AuthError, DEFAULT_PASSWORD
from motor_web import Commands, CommandError, WebAccess


@pytest.fixture
def accounts():
    store = Accounts(":memory:")
    token, _ = store.login("admin", DEFAULT_PASSWORD, "setup")
    store.change_password(token, DEFAULT_PASSWORD, "ChangedAdmin!2026")
    yield store
    store.db.close()


def ready_user(store, permissions):
    store.create("operator", "OperatorTemp!2026", permissions)
    token, _ = store.login("operator", "OperatorTemp!2026", "test")
    store.change_password(token, "OperatorTemp!2026", "OperatorReady!2026")
    return store.login("operator", "OperatorReady!2026", "test")[0]


def test_bootstrap_password_required_and_no_plaintext_persistence(tmp_path):
    path = tmp_path / "auth.sqlite3"
    store = Accounts(path)
    token, user = store.login("admin", DEFAULT_PASSWORD, "test")
    assert user["must_change_password"]
    with pytest.raises(AuthError, match="đổi mật khẩu"):
        store.require(token, "start")
    store.change_password(token, DEFAULT_PASSWORD, "ChangedAdmin!2026")
    with pytest.raises(AuthError):
        store.session(token)
    store.db.close()
    assert DEFAULT_PASSWORD.encode() not in path.read_bytes()
    assert b"ChangedAdmin!2026" not in path.read_bytes()
    restored = Accounts(path)
    assert not restored.login("admin", "ChangedAdmin!2026", "test")[1]["must_change_password"]
    with pytest.raises(AuthError):
        restored.login("admin", DEFAULT_PASSWORD, "test")
    restored.db.close()


def test_permission_updates_password_reset_disable_and_session_expiry(accounts):
    token = ready_user(accounts, ["telemetry", "start", "stop"])
    assert accounts.require(token, "start")
    accounts.update("operator", {"permissions": ["telemetry"]})
    with pytest.raises(AuthError):
        accounts.require(token, "start")
    accounts.update("operator", {"password": "NewTemporary!2026"})
    with pytest.raises(AuthError):
        accounts.session(token)
    token, _ = accounts.login("operator", "NewTemporary!2026", "test")
    with pytest.raises(AuthError):
        accounts.require(token, "telemetry")
    accounts.change_password(token, "NewTemporary!2026", "NewPermanent!2026")
    token, _ = accounts.login("operator", "NewPermanent!2026", "test")
    accounts.update("operator", {"active": False})
    with pytest.raises(AuthError):
        accounts.session(token)
    token, _ = accounts.login("admin", "ChangedAdmin!2026", "test")
    key = next(k for k, v in accounts.sessions.items() if v[0] == "admin")
    accounts.sessions[key] = ("admin", time.monotonic() - 1)
    with pytest.raises(AuthError):
        accounts.session(token)


def test_last_admin_password_rules_permission_validation_and_rate_limit(accounts):
    with pytest.raises(AuthError):
        accounts.update("admin", {"active": False})
    for permissions in (["start"], ["calibration"], "telemetry", [True]):
        with pytest.raises(AuthError):
            accounts.create("baduser", "TemporaryPass!2026", permissions)
    for _ in range(10):
        with pytest.raises(AuthError) as caught:
            accounts.login("missing", "bad", "limited")
        assert caught.value.status == 401
    with pytest.raises(AuthError) as caught:
        accounts.login("admin", "ChangedAdmin!2026", "limited")
    assert caught.value.status == 429


def test_self_password_change_requires_explicit_admin_permission(accounts):
    token = ready_user(accounts, ["telemetry"])
    assert not accounts.session(token)["must_change_password"]
    # Admin-required temporary password change is permitted once without ongoing permission.
    with accounts.db:
        accounts.db.execute("UPDATE users SET must_change=1 WHERE username='operator'")
    assert accounts.session(token)["must_change_password"]
    with pytest.raises(AuthError):
        accounts.require(token, "telemetry")
    accounts.change_password(token, "OperatorReady!2026", "OperatorFirst!2026")
    token, _ = accounts.login("operator", "OperatorFirst!2026", "test")
    with pytest.raises(AuthError) as denied:
        accounts.change_password(token, "OperatorFirst!2026", "OperatorChanged!2026")
    assert denied.value.status == 403
    accounts.update("operator", {"permissions": ["telemetry", "change_password"]})
    accounts.change_password(token, "OperatorFirst!2026", "OperatorChanged!2026")
    with pytest.raises(AuthError):
        accounts.session(token)
    token, _ = accounts.login("operator", "OperatorChanged!2026", "test")
    accounts.update("operator", {"permissions": ["telemetry"]})
    with pytest.raises(AuthError):
        accounts.change_password(token, "OperatorChanged!2026", "OperatorAgain!2026")


def test_revoked_queued_command_never_writes_usb(accounts):
    token = ready_user(accounts, ["telemetry", "start", "stop"])
    commands, stream = Commands(), Stream()
    with ThreadPoolExecutor() as pool:
        result = pool.submit(commands.submit, {"type": "run"}, snapshot(), lambda: accounts.require(token, "start"))
        wait_pending(commands)
        accounts.update("operator", {"permissions": ["telemetry"]})
        commands.write_next(stream)
        with pytest.raises(CommandError, match="thu hồi"):
            result.result(timeout=1)
    assert stream.written == []


def test_http_closed_access_and_granular_rejection_before_motor_queue(accounts):
    token = ready_user(accounts, ["telemetry"])
    access = WebAccess(accounts=accounts)
    monitor, _ = monitor_with_model()
    with ThreadingHTTPServer(("127.0.0.1", 0), agent.http_handler(monitor, access)) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        client = HTTPConnection(*server.server_address, timeout=4)
        def request(method, path, payload=None, session=None):
            headers = {"Content-Type": "application/json", "X-Motor-Agent": "1"}
            if session:
                headers["Cookie"] = f"motor_session={session}"
            client.request(method, path, json.dumps(payload) if payload is not None else None, headers)
            response = client.getresponse()
            return response.status, json.loads(response.read())
        try:
            for path in ("/api/motor/live", "/api/auth/session", "/api/admin/users"):
                assert request("GET", path)[0] == 401
            assert request("POST", "/api/auth/register", {})[0] == 401
            assert request("GET", "/api/motor/live", session=token)[0] == 200
            assert request("GET", "/api/admin/users", session=token)[0] == 403
            assert request("GET", "/api/admin/audit", session=token)[0] == 403
            assert request("POST", "/api/admin/users", {"username": "hack", "is_admin": True}, token)[0] == 403
            for command in ({"type": "run"}, {"type": "halt"}, {"type": "pwm", "value": 75}):
                assert request("POST", "/api/motor/command", command)[0] == 401
                assert request("POST", "/api/motor/command", command, token)[0] == 403
                assert monitor.commands.pending is None
            for command in ({"type": "direction", "value": "ccw"}, {"type": "ml", "value": True}):
                assert request("POST", "/api/motor/command", command, token)[0] == 400
                assert monitor.commands.pending is None
            assert request("POST", "/api/motor/reset-alarm", {}, token)[0] == 403
            assert request("POST", "/api/auth/password", {"current_password": "OperatorReady!2026", "password": "BypassedPassword!2026"}, token)[0] == 403
            assert request("POST", "/api/motor/command", {"type": []}, token)[0] == 400
            admin, _ = accounts.login("admin", "ChangedAdmin!2026", "admin")
            assert request("POST", "/api/admin/users", {"username": "viewer", "password": "ViewerTemporary!2026", "permissions": ["telemetry"]}, admin)[0] == 201
            assert request("POST", "/api/admin/user", {"username": "operator", "permissions": []}, admin)[0] == 200
            assert request("GET", "/api/motor/live", session=token)[0] == 403
            assert request("POST", "/api/auth/logout", {}, token)[0] == 200
            assert request("GET", "/api/auth/session", session=token)[0] == 401
        finally:
            client.close()
            server.shutdown()
            worker.join()
