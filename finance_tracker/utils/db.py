"""
db.py — SQLite schema & database helpers
Personal Finance Tracker | Dhruv Dedhia
"""

import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "finance.db"


# ─── Schema DDL ───────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    date          TEXT    NOT NULL,          -- ISO-8601: YYYY-MM-DD
    description   TEXT    NOT NULL,
    amount        REAL    NOT NULL,          -- positive = income, negative = expense
    category      TEXT    NOT NULL,
    subcategory   TEXT,
    type          TEXT    NOT NULL CHECK(type IN ('income','expense')),
    payment_mode  TEXT,                      -- cash / UPI / card / netbanking
    notes         TEXT,
    created_at    TEXT    DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS budgets (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    category      TEXT    NOT NULL,
    month         TEXT    NOT NULL,          -- YYYY-MM
    budget_amount REAL    NOT NULL,
    UNIQUE(category, month)
);

CREATE TABLE IF NOT EXISTS savings_goals (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    goal_name     TEXT    NOT NULL,
    target_amount REAL    NOT NULL,
    saved_amount  REAL    DEFAULT 0,
    deadline      TEXT,
    created_at    TEXT    DEFAULT (datetime('now'))
);
"""

CATEGORIES = [
    "Food & Dining",
    "Transport",
    "Shopping",
    "Housing & Utilities",
    "Health & Fitness",
    "Entertainment",
    "Education",
    "Travel",
    "Salary",
    "Freelance",
    "Investment",
    "Other",
]


def get_connection() -> sqlite3.Connection:
    """Return a connection with row_factory set for dict-like access."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Create all tables if they don't exist yet."""
    with get_connection() as conn:
        conn.executescript(SCHEMA)
    print(f"[db] Database ready → {DB_PATH}")


def reset_db() -> None:
    """Drop & recreate all tables (use only during development)."""
    if DB_PATH.exists():
        os.remove(DB_PATH)
    init_db()
    print("[db] Database reset complete.")


if __name__ == "__main__":
    init_db()
