import sqlite3
from pathlib import Path
from typing import List, Tuple


DB_PATH = Path("datamind_ai.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                company TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                file_name TEXT NOT NULL,
                query TEXT NOT NULL,
                response TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()


def add_analysis(user_id: int, file_name: str, query: str, response: str) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO analyses (user_id, file_name, query, response)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, file_name, query, response),
        )
        conn.commit()


def get_user_analyses(user_id: int, limit: int = 50) -> List[Tuple]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT file_name, query, response, created_at
            FROM analyses
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [tuple(row) for row in rows]

