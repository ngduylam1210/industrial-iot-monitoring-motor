"""Cổng kiểm tra Internet phải từ chối bootstrap chưa đổi, không tạo DB mới."""
import importlib.util
from pathlib import Path
import sqlite3
import sys

import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motor_auth import password_hash

CHECK_PATH = Path(__file__).resolve().parents[3] / "tools/check_public_web.py"
spec = importlib.util.spec_from_file_location("check_public_web", CHECK_PATH)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def test_no_database_is_not_created(monkeypatch, tmp_path):
    path = tmp_path / "missing.sqlite3"
    monkeypatch.setenv("MOTOR_AUTH_DB", str(path))
    assert checker.main() == 1
    assert not path.exists()


@pytest.mark.parametrize("password,pending,active,expected", [
    ("PrivateAdmin!2026", 1, 1, 1),
    ("MotorAdmin!2026", 0, 1, 1),
    ("PrivateAdmin!2026", 0, 0, 1),
    ("PrivateAdmin!2026", 0, 1, 0),
])
def test_admin_gate(monkeypatch, tmp_path, password, pending, active, expected):
    path = tmp_path / "accounts.sqlite3"
    salt = "0123456789abcdef0123456789abcdef"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE users(salt TEXT,digest TEXT,must_change INTEGER,admin INTEGER,active INTEGER)")
        db.execute("INSERT INTO users VALUES (?,?,?,?,?)", (salt, password_hash(password, salt), pending, 1, active))
    monkeypatch.setenv("MOTOR_AUTH_DB", str(path))
    assert checker.main() == expected
