"""Local ministry administration and auditable finance foundations for K2VORA.

This is a local-first ledger, not a payment processor or bank integration. Amounts are
stored as integer minor units to avoid floating-point currency errors.
"""
from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation


class MinistryDatabase:
    def __init__(self, path: str | Path):
        self.path = str(path)
        self._initialize()

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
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

    def _initialize(self):
        with self.session() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS members(
              id INTEGER PRIMARY KEY, member_no TEXT UNIQUE, full_name TEXT NOT NULL,
              phone TEXT DEFAULT '', email TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'active',
              created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS departments(
              id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, description TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS member_departments(
              member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
              department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
              role TEXT NOT NULL DEFAULT 'member', PRIMARY KEY(member_id,department_id));
            CREATE TABLE IF NOT EXISTS attendance(
              id INTEGER PRIMARY KEY, member_id INTEGER REFERENCES members(id) ON DELETE SET NULL,
              attendee_name TEXT NOT NULL, service_name TEXT NOT NULL, attended_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(
              id INTEGER PRIMARY KEY, title TEXT NOT NULL, starts_at TEXT NOT NULL,
              location TEXT DEFAULT '', description TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS finance_transactions(
              id INTEGER PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('income','expense')),
              category TEXT NOT NULL, amount_minor INTEGER NOT NULL CHECK(amount_minor > 0),
              currency TEXT NOT NULL, reference TEXT DEFAULT '', description TEXT DEFAULT '',
              occurred_at TEXT NOT NULL, created_by TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS finance_audit(
              id INTEGER PRIMARY KEY, transaction_id INTEGER NOT NULL,
              action TEXT NOT NULL, actor TEXT NOT NULL, details TEXT NOT NULL,
              created_at TEXT NOT NULL);
            """)

    @staticmethod
    def amount_to_minor(amount) -> int:
        try:
            value = Decimal(str(amount))
        except InvalidOperation as exc:
            raise ValueError("Enter a valid amount.") from exc
        if not value.is_finite() or value <= 0 or value.as_tuple().exponent < -2:
            raise ValueError("Amount must be positive and have no more than two decimal places.")
        return int(value * 100)

    def add_member(self, full_name: str, member_no: str = "", phone: str = "", email: str = "") -> int:
        name = full_name.strip()
        if not name:
            raise ValueError("Member name is required.")
        with self.session() as db:
            cur = db.execute("INSERT INTO members(member_no,full_name,phone,email,created_at) VALUES(?,?,?,?,?)",
                             (member_no.strip() or None, name, phone.strip(), email.strip(), _now()))
            return cur.lastrowid

    def add_department(self, name: str, description: str = "") -> int:
        name = name.strip()
        if not name:
            raise ValueError("Department name is required.")
        with self.session() as db:
            cur = db.execute("INSERT INTO departments(name,description) VALUES(?,?)", (name, description.strip()))
            return cur.lastrowid

    def assign_member(self, member_id: int, department_id: int, role: str = "member"):
        role = role.strip()
        if not role:
            raise ValueError("Department role is required.")
        with self.session() as db:
            db.execute("INSERT INTO member_departments(member_id,department_id,role) VALUES(?,?,?)",
                       (member_id, department_id, role))

    def record_attendance(self, attendee_name: str, service_name: str, member_id: int | None = None,
                          attended_at: str | None = None) -> int:
        if not attendee_name.strip() or not service_name.strip():
            raise ValueError("Attendee and service names are required.")
        with self.session() as db:
            cur = db.execute("INSERT INTO attendance(member_id,attendee_name,service_name,attended_at) VALUES(?,?,?,?)",
                             (member_id, attendee_name.strip(), service_name.strip(), attended_at or _now()))
            return cur.lastrowid

    def add_event(self, title: str, starts_at: str, location: str = "", description: str = "") -> int:
        if not title.strip() or not starts_at.strip():
            raise ValueError("Event title and start time are required.")
        with self.session() as db:
            cur = db.execute("INSERT INTO events(title,starts_at,location,description) VALUES(?,?,?,?)",
                             (title.strip(), starts_at.strip(), location.strip(), description.strip()))
            return cur.lastrowid

    def record_transaction(self, kind: str, category: str, amount, currency: str,
                           actor: str, reference: str = "", description: str = "",
                           occurred_at: str | None = None) -> int:
        if kind not in {"income", "expense"}:
            raise ValueError("Transaction kind must be income or expense.")
        if not category.strip() or not currency.strip() or not actor.strip():
            raise ValueError("Category, currency and recording user are required.")
        currency_code = currency.strip().upper()
        try:
            decimal_amount = Decimal(str(amount))
        except InvalidOperation as exc:
            raise ValueError("Enter a valid amount.") from exc
        if currency_code in {"UGX", "TZS", "RWF"} and decimal_amount != decimal_amount.to_integral_value():
            raise ValueError(f"{currency_code} amounts must be whole currency units.")
        minor = self.amount_to_minor(amount)
        now = _now()
        with self.session() as db:
            cur = db.execute("""INSERT INTO finance_transactions
                (kind,category,amount_minor,currency,reference,description,occurred_at,created_by,created_at)
                VALUES(?,?,?,?,?,?,?,?,?)""",
                (kind, category.strip(), minor, currency.strip().upper(), reference.strip(),
                 description.strip(), occurred_at or now, actor.strip(), now))
            transaction_id = cur.lastrowid
            db.execute("INSERT INTO finance_audit(transaction_id,action,actor,details,created_at) VALUES(?,?,?,?,?)",
                       (transaction_id, "created", actor.strip(),
                        f"{kind}:{category.strip()}:{minor}:{currency.strip().upper()}", now))
            return transaction_id

    def financial_summary(self, currency: str) -> dict:
        with self.session() as db:
            rows = db.execute("""SELECT kind,COALESCE(SUM(amount_minor),0) total
                FROM finance_transactions WHERE currency=? GROUP BY kind""", (currency.upper(),)).fetchall()
        totals = {row["kind"]: row["total"] for row in rows}
        income, expense = totals.get("income", 0), totals.get("expense", 0)
        return {"currency": currency.upper(), "income_minor": income,
                "expense_minor": expense, "balance_minor": income-expense}

    def list_transactions(self, limit: int = 100):
        with self.session() as db:
            return [dict(row) for row in db.execute(
                "SELECT * FROM finance_transactions ORDER BY occurred_at DESC,id DESC LIMIT ?",
                (max(1, min(int(limit), 1000)),)).fetchall()]


def _now():
    return datetime.now(timezone.utc).isoformat()
