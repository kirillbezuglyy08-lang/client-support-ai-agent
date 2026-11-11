
import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "inquiries.db"


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS inquiries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER,
                message TEXT NOT NULL,
                category TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def save_inquiry(telegram_id, message, category):
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO inquiries
            (telegram_id, message, category, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (telegram_id, message, category, created_at)
        )
def get_recent_inquiries():
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            """
            SELECT id, message, category, created_at
            FROM inquiries
            ORDER BY id DESC
            LIMIT 5
            """
        ).fetchall()