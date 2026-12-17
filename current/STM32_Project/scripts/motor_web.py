"""Single-origin web hosting and serialized CDC requests. No serial port ownership."""
from __future__ import annotations

from http.cookies import SimpleCookie
import json
import mimetypes
from pathlib import Path
import secrets
from threading import Event, Lock
import time
from motor_auth import Accounts, AuthError, SESSION_SECONDS


class CommandError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


class Commands:
    def __init__(self):
        self.lock = Lock()
        self.pending = None
        self.counter = secrets.randbelow(1_000_000_000) + 1

    def submit(self, command, snapshot, authorize=None):
        if not isinstance(command, dict):
            raise CommandError(400, "Lệnh không hợp lệ")
        kind, value = command.get("type"), command.get("value")
        if kind == "pwm" and type(value) is int and value in (0, 75, 100):
            wire = f"PWM {value}"
        elif kind in ("run", "halt"):
            wire = kind.upper()
        else:
            raise CommandError(400, "Lệnh hoặc mức PWM không hợp lệ")
        if snapshot["connection"] != "Connected" or not snapshot.get("control_supported"):
            raise CommandError(409, "Chờ firmware hỗ trợ điều khiển và trạng thái mới")
        if (kind == "run" or (kind == "pwm" and value != 0)) and snapshot.get("direction") != "cw":
            raise CommandError(409, "Chỉ hỗ trợ quay thuận; dừng và kiểm tra firmware tại thiết bị")
        if kind != "halt" and (snapshot["fault"] or snapshot.get("retry_state") != 0):
            raise CommandError(409, "Đang có lỗi hoặc đang thử lại; dùng PB12 để reset tại chỗ")
        with self.lock:
            if self.pending:
                if kind != "halt":
                    raise CommandError(409, "Đang chờ phản hồi lệnh trước")
                self.pending["error"] = "Lệnh bị hủy bởi yêu cầu dừng"
                self.pending["done"].set()
            self.counter = self.counter % 2_000_000_000 + 1
            request = dict(id=self.counter, wire=wire, done=Event(), sent=False, authorize=authorize,
                           deadline=time.monotonic() + 3, error=None)
            self.pending = request
        if not request["done"].wait(3):
            with self.lock:
                if self.pending is request:
                    self.pending = None
            raise CommandError(504, "Hết thời gian chờ ACK; kết quả chưa xác định. Không tự gửi lại lệnh chạy.")
        if request["error"]:
            raise CommandError(409, request["error"])
        return {"accepted": True, "id": request["id"]}

    def write_next(self, stream):
        with self.lock:
            request = self.pending
            if not request or request["sent"] or time.monotonic() >= request["deadline"]:
                return
            try:
                if request.get("authorize"):
                    request["authorize"]()
            except AuthError:
                request["error"] = "Quyền hoặc phiên đã bị thu hồi; lệnh chưa gửi xuống USB."
                self.pending = None
                request["done"].set()
                return
            message = f'M{request["id"]} {request["wire"]}\n'.encode("ascii")
            request["sent"] = True
            if stream.write(message) != len(message):
                raise OSError("Incomplete motor command")

    def ack(self, identifier, ok):
        with self.lock:
            request = self.pending
            if request and request["id"] == identifier and request["sent"]:
                request["error"] = None if ok else "STM32 từ chối: kiểm tra bảo vệ và mức PWM 0%, 75%, 100%"
                self.pending = None
                request["done"].set()

    def disconnect(self):
        with self.lock:
            if self.pending:
                self.pending["error"] = "Mất USB; kết quả lệnh chưa xác định"
                self.pending["done"].set()
                self.pending = None


class WebAccess:
    def __init__(self, dist=None, secure_cookie=False, accounts=None):
        self.accounts = accounts or Accounts()
        self.dist = Path(dist).resolve() if dist else None
        self.secure_cookie = secure_cookie

    def token(self, handler):
        cookie = SimpleCookie()
        try:
            cookie.load(handler.headers.get("Cookie", ""))
            session = cookie.get("motor_session")
            return session.value if session else ""
        except Exception:
            return ""

    def require(self, handler, permission=None, **kwargs):
        return self.accounts.require(self.token(handler), permission, **kwargs)

    def cookie(self, token, clear=False):
        value = f"motor_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={0 if clear else SESSION_SECONDS}"
        return value + ("; Secure" if self.secure_cookie else "")

    def login(self, handler, payload):
        token, user = self.accounts.login(payload.get("username"), payload.get("password"), handler.client_address[0])
        handler.respond(200, {"authenticated": True, "user": user}, {"Set-Cookie": self.cookie(token)})

    def static(self, handler):
        if not self.dist:
            handler.respond(404, {"error": "Build dashboard and start agent with --web"})
            return
        # Reject traversal, including percent-encoded and backslash paths.
        from urllib.parse import unquote, urlsplit
        path = urlsplit(handler.path).path
        if path in ("/", "/iot-monitoring"):
            query = urlsplit(handler.path).query
            handler.respond(302, {}, {"Location": "/iot-monitoring/" + ("?" + query if query else "")})
            return
        if not path.startswith("/iot-monitoring/"):
            handler.respond(404, {"error": "Not found"})
            return
        name = unquote(path[len("/iot-monitoring/"):]).replace("\\", "/")
        file = (self.dist / (name or "index.html")).resolve()
        if not file.is_relative_to(self.dist) or not file.is_file():
            handler.respond(404, {"error": "Not found"})
            return
        body = file.read_bytes()
        handler.send_response(200)
        handler.send_header("Content-Type", mimetypes.guess_type(file.name)[0] or "application/octet-stream")
        handler.send_header("Content-Length", str(len(body)))
        handler.send_header("Cache-Control", "no-cache")
        handler.send_header("X-Content-Type-Options", "nosniff")
        handler.send_header("Content-Security-Policy", "frame-ancestors 'none'; object-src 'none'; base-uri 'self'")
        handler.end_headers()
        handler.wfile.write(body)


def read_json(handler):
    try:
        length = int(handler.headers.get("Content-Length", "0"))
        if not 0 < length <= 4096:
            raise ValueError()
        payload = json.loads(handler.rfile.read(length))
        if not isinstance(payload, dict):
            raise ValueError()
        return payload
    except (ValueError, UnicodeError):
        raise CommandError(400, "JSON không hợp lệ hoặc quá dài")
