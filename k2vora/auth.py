"""Local K2VORA authentication with one desktop session and role-based access."""
from __future__ import annotations
import hashlib
import hmac
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone

ROLES = ("admin", "operator", "finance", "viewer")
ITERATIONS = 600_000


class AuthStore:
    def __init__(self, path: str | Path):
        self.path = str(path)
        with self.session() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                salt BLOB NOT NULL, password_hash BLOB NOT NULL, role TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
                last_login TEXT)""")

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    @contextmanager
    def session(self):
        db = self.connect()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def has_users(self) -> bool:
        with self.session() as db:
            return db.execute("SELECT 1 FROM users LIMIT 1").fetchone() is not None

    @staticmethod
    def _hash(password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)

    def create_user(self, username: str, password: str, role: str = "operator") -> int:
        username = username.strip()
        if len(username) < 3:
            raise ValueError("Username must contain at least three characters.")
        if len(password) < 12:
            raise ValueError("Password must contain at least twelve characters.")
        if role not in ROLES:
            raise ValueError("Select a valid user role.")
        salt = os.urandom(16)
        digest = self._hash(password, salt)
        with self.session() as db:
            cur = db.execute(
                "INSERT INTO users(username,salt,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                (username, salt, digest, role, datetime.now(timezone.utc).isoformat()))
            return cur.lastrowid

    def authenticate(self, username: str, password: str) -> dict | None:
        with self.session() as db:
            row = db.execute("SELECT * FROM users WHERE username=? AND active=1",
                             (username.strip(),)).fetchone()
            if row is None:
                # Keep the failed-user path computationally comparable.
                self._hash(password, b"\0" * 16)
                return None
            candidate = self._hash(password, row["salt"])
            if not hmac.compare_digest(candidate, row["password_hash"]):
                return None
            db.execute("UPDATE users SET last_login=? WHERE id=?",
                       (datetime.now(timezone.utc).isoformat(), row["id"]))
            return {"id": row["id"], "username": row["username"], "role": row["role"]}

    def list_users(self) -> list[dict]:
        with self.session() as db:
            rows = db.execute("SELECT id,username,role,active,created_at,last_login FROM users ORDER BY username").fetchall()
            return [dict(row) for row in rows]
