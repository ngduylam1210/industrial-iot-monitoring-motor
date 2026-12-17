"""Tài khoản cục bộ do Admin cấp; chỉ dùng thư viện chuẩn Python."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
from threading import RLock
import time

PERMISSIONS = ("telemetry", "start", "stop", "pwm", "direction", "ml", "reset_pc", "export", "demo", "change_password")
DEFAULT_PASSWORD = "MotorAdmin!2026"
SESSION_SECONDS = 8 * 3600


class AuthError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 600_000).hex()


def validate_password(password):
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        raise AuthError(400, "Mật khẩu cần từ 12 đến 128 ký tự.")


class Accounts:
    def __init__(self, path=None):
        if path is None:
            path = os.environ.get("MOTOR_AUTH_DB") or str(Path(__file__).resolve().parents[2] / ".local" / "motor-auth.sqlite3")
        if str(path) != ":memory:":
            Path(path).resolve().parent.mkdir(parents=True, exist_ok=True)
        self.lock = RLock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.sessions = {}
        self.failures = {}
        self.dummy_salt = secrets.token_hex(16)
        with self.lock, self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, event TEXT NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, salt TEXT NOT NULL, digest TEXT NOT NULL, admin INTEGER NOT NULL, active INTEGER NOT NULL, must_change INTEGER NOT NULL, permissions TEXT NOT NULL)")
            if not self.db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                self.create(os.environ.get("MOTOR_ADMIN_USER", "admin"), os.environ.get("MOTOR_ADMIN_PASSWORD", DEFAULT_PASSWORD), [], True)

    def audit(self, event):
        with self.lock, self.db:
            self.db.execute("INSERT INTO audit(event) VALUES (?)", (json.dumps(event),))

    def audit_history(self):
        with self.lock:
            return [dict(at=row["at"], **json.loads(row["event"])) for row in self.db.execute("SELECT at,event FROM audit ORDER BY id DESC LIMIT 100")]

    def public(self, row):
        return dict(username=row["username"], is_admin=bool(row["admin"]), active=bool(row["active"]),
                    must_change_password=bool(row["must_change"]),
                    permissions=list(PERMISSIONS) if row["admin"] else json.loads(row["permissions"]))

    def permissions(self, values):
        if not isinstance(values, list) or any(not isinstance(v, str) or v not in PERMISSIONS for v in values):
            raise AuthError(400, "Danh sách quyền không hợp lệ.")
        if "start" in values and "stop" not in values:
            raise AuthError(400, "Quyền Chạy luôn cần kèm quyền Dừng.")
        return sorted(set(values))

    def create(self, username, password, permissions, admin=False):
        if not isinstance(username, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{3,40}", username):
            raise AuthError(400, "Tên đăng nhập cần 3–40 ký tự chữ, số, _, . hoặc -.")
        validate_password(password)
        permissions = self.permissions(permissions)
        if type(admin) is not bool:
            raise AuthError(400, "Vai trò không hợp lệ.")
        salt = secrets.token_hex(16)
        digest = password_hash(password, salt)
        with self.lock, self.db:
            if self.db.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
                raise AuthError(409, "Tên đăng nhập đã tồn tại.")
            self.db.execute("INSERT INTO users VALUES (?,?,?,?,?,?,?)", (username, salt, digest, int(admin), 1, 1, json.dumps(permissions)))

    def login(self, username, password, address):
        if not isinstance(username, str) or not isinstance(password, str) or len(username) > 40 or len(password) > 128:
            raise AuthError(401, "Tên đăng nhập hoặc mật khẩu không đúng.")
        now = time.monotonic()
        with self.lock:
            self.failures = {key: times for key, times in self.failures.items() if times[-1] > now - 60}
            attempts = [t for t in self.failures.get(address, []) if t > now - 60]
            if len(attempts) >= 10:
                raise AuthError(429, "Đăng nhập sai nhiều lần. Thử lại sau một phút.")
            row = self.db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            digest = password_hash(password, row["salt"] if row else self.dummy_salt)
            if not row or not hmac.compare_digest(digest, row["digest"]) or not row["active"]:
                if len(self.failures) >= 1024:
                    self.failures.pop(next(iter(self.failures)))
                self.failures[address] = attempts + [now]
                raise AuthError(401, "Tên đăng nhập hoặc mật khẩu không đúng.")
            self.failures.pop(address, None)
            self.sessions = {key: value for key, value in self.sessions.items() if value[1] > now}
            own = [key for key, value in self.sessions.items() if value[0] == username]
            for key in own[:-7]:
                self.sessions.pop(key, None)
            token = secrets.token_urlsafe(32)
            self.sessions[hashlib.sha256(token.encode()).hexdigest()] = (username, now + SESSION_SECONDS)
            return token, self.public(row)

    def session(self, token):
        with self.lock:
            key = hashlib.sha256(token.encode()).hexdigest()
            session = self.sessions.get(key)
            if not session or session[1] <= time.monotonic():
                self.sessions.pop(key, None)
                raise AuthError(401, "Phiên hết hạn. Vui lòng đăng nhập.")
            row = self.db.execute("SELECT * FROM users WHERE username=?", (session[0],)).fetchone()
            if not row or not row["active"]:
                raise AuthError(401, "Tài khoản đã bị khóa.")
            return self.public(row)

    def require(self, token, permission=None, admin=False, allow_change=False):
        user = self.session(token)
        if user["must_change_password"] and not allow_change:
            raise AuthError(403, "Cần đổi mật khẩu trước khi sử dụng.")
        if admin and not user["is_admin"]:
            raise AuthError(403, "Chỉ Admin được quản lý tài khoản.")
        if permission and permission not in user["permissions"]:
            raise AuthError(403, "Cần quyền truy cập. Liên hệ Admin.")
        return user

    def logout(self, token):
        with self.lock:
            self.sessions.pop(hashlib.sha256(token.encode()).hexdigest(), None)

    def revoke(self, username):
        self.sessions = {key: value for key, value in self.sessions.items() if value[0] != username}

    def change_password(self, token, old, new):
        validate_password(new)
        if not isinstance(old, str) or len(old) > 128 or new == old:
            raise AuthError(400, "Mật khẩu mới phải khác mật khẩu hiện tại.")
        with self.lock:
            user = self.session(token)
            if not user["is_admin"] and "change_password" not in user["permissions"] and not user["must_change_password"]:
                raise AuthError(403, "Chỉ Admin hoặc tài khoản được Admin cho phép mới được tự đổi mật khẩu.")
            row = self.db.execute("SELECT * FROM users WHERE username=?", (user["username"],)).fetchone()
            if not hmac.compare_digest(password_hash(old, row["salt"]), row["digest"]):
                raise AuthError(403, "Mật khẩu hiện tại không đúng.")
            self._set_password(user["username"], new, False)

    def _set_password(self, username, password, force):
        salt = secrets.token_hex(16)
        with self.db:
            self.db.execute("UPDATE users SET salt=?, digest=?, must_change=? WHERE username=?", (salt, password_hash(password, salt), int(force), username))
        self.revoke(username)

    def users(self):
        with self.lock:
            return [self.public(row) for row in self.db.execute("SELECT * FROM users ORDER BY username")]

    def update(self, username, payload):
        with self.lock, self.db:
            row = self.db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            if not row:
                raise AuthError(404, "Không tìm thấy tài khoản.")
            active = payload.get("active", bool(row["active"]))
            if type(active) is not bool:
                raise AuthError(400, "Trạng thái tài khoản không hợp lệ.")
            permissions = self.permissions(payload.get("permissions", json.loads(row["permissions"])))
            if row["admin"] and row["active"] and not active and self.db.execute("SELECT COUNT(*) FROM users WHERE admin=1 AND active=1").fetchone()[0] <= 1:
                raise AuthError(409, "Không thể khóa Admin hoạt động cuối cùng.")
            password = payload.get("password")
            if password is not None:
                validate_password(password)
            self.db.execute("UPDATE users SET active=?, permissions=? WHERE username=?", (int(active), json.dumps(permissions), username))
            if password is not None:
                self._set_password(username, password, True)
            if not active:
                self.revoke(username)
