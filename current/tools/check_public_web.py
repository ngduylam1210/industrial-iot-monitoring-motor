"""Kiểm tra tài khoản trước khi mở cổng web ra Internet; không mở COM."""
import hashlib
import hmac
import os
from pathlib import Path
import sqlite3
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    project_root = Path(__file__).resolve().parents[2]
    database = Path(os.environ.get("MOTOR_AUTH_DB") or project_root / "current/.local/motor-auth.sqlite3").resolve()
    if not database.is_file():
        print("Cần chạy start_web.ps1 và đổi mật khẩu Admin tại http://127.0.0.1:8765 trước khi mở Internet.")
        return 1
    try:
        with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as connection:
            admins = connection.execute("SELECT salt,digest,must_change FROM users WHERE admin=1 AND active=1").fetchall()
        if not admins or any(row[2] for row in admins):
            print("Cần có Admin hoạt động đã đổi mật khẩu; hoàn tất bước này trên local trước.")
            return 1
        for salt, digest, _ in admins:
            default_digest = hashlib.pbkdf2_hmac("sha256", b"MotorAdmin!2026", bytes.fromhex(salt), 600_000).hex()
            if hmac.compare_digest(default_digest, digest):
                print("Admin còn dùng mật khẩu mặc định. Hãy đổi mật khẩu trước khi mở Internet.")
                return 1
    except (sqlite3.Error, ValueError):
        print("Không đọc được cơ sở dữ liệu tài khoản. Kiểm tra MOTOR_AUTH_DB.")
        return 1
    print("Tài khoản sẵn sàng cho HTTPS Internet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
