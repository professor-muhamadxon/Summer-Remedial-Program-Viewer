"""SQLite ulanish va schema boshqaruvi."""
import sqlite3
from contextlib import contextmanager

from .paths import data_path

DB_PATH = data_path("data.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jshshir TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    phone TEXT,
    course TEXT,
    group_name TEXT,
    direction TEXT,
    edu_form TEXT,
    debt_subject_count INTEGER DEFAULT 0,
    per_subject_price REAL DEFAULT 0,
    contract_total REAL DEFAULT 0,
    grant_percent TEXT,
    grant_amount REAL DEFAULT 0,
    sheet_debt REAL DEFAULT 0,
    sheet_paid REAL DEFAULT 0,
    sheet_refunded REAL DEFAULT 0,
    updated_at TEXT,
    manual_overrides TEXT DEFAULT '[]',
    phone_contacted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    default_price REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS student_subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id),
    subject_id INTEGER NOT NULL REFERENCES subjects(id),
    amount_due REAL NOT NULL,
    UNIQUE(student_id, subject_id)
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_subject_id INTEGER NOT NULL REFERENCES student_subjects(id),
    amount REAL NOT NULL,
    paid_at TEXT NOT NULL,
    staff_note TEXT,
    is_cancelled INTEGER DEFAULT 0,
    cancelled_at TEXT
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS ki_subject_priority (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_name TEXT NOT NULL UNIQUE,
    priority_order INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_students_direction ON students(direction);
CREATE INDEX IF NOT EXISTS idx_students_group ON students(group_name);
CREATE INDEX IF NOT EXISTS idx_student_subjects_student ON student_subjects(student_id);
CREATE INDEX IF NOT EXISTS idx_payments_student_subject ON payments(student_subject_id);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    """Eski bazalarga yangi ustunlarni qoʻshadi (mavjud maʼlumot yoʻqolmaydi)."""
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(students)")}
    if "manual_overrides" not in cols:
        conn.execute("ALTER TABLE students ADD COLUMN manual_overrides TEXT DEFAULT '[]'")
    if "phone_contacted" not in cols:
        conn.execute("ALTER TABLE students ADD COLUMN phone_contacted INTEGER DEFAULT 0")


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        _migrate(conn)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def db_cursor(commit: bool = False):
    conn = get_connection()
    try:
        cur = conn.cursor()
        yield cur
        if commit:
            conn.commit()
    finally:
        conn.close()
