import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DB_PATH = Path("healthlake_payer.db")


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
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sttm_mappings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_area TEXT NOT NULL,
                source_system TEXT NOT NULL,
                source_table TEXT NOT NULL,
                source_column TEXT NOT NULL,
                source_type TEXT NOT NULL,
                transformation_rule TEXT NOT NULL,
                target_layer TEXT NOT NULL,
                target_table TEXT NOT NULL,
                target_column TEXT NOT NULL,
                target_type TEXT NOT NULL,
                nullable TEXT NOT NULL DEFAULT 'Y',
                scd_type TEXT NOT NULL DEFAULT 'Type 1',
                dq_rule TEXT DEFAULT '',
                etl_pattern TEXT DEFAULT 'Informatica Expression / Ab Initio Reformat',
                status TEXT NOT NULL DEFAULT 'Approved',
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS initiatives (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                initiative_name TEXT NOT NULL,
                feature_name TEXT NOT NULL,
                release_version TEXT NOT NULL,
                subject_area TEXT NOT NULL,
                business_requirement TEXT NOT NULL,
                data_requirement TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'High',
                status TEXT NOT NULL DEFAULT 'In Progress',
                owner TEXT NOT NULL DEFAULT 'Data Tech Lead',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS raid_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                initiative_name TEXT NOT NULL,
                item_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT NOT NULL,
                mitigation TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Open',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS etl_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id TEXT NOT NULL,
                pipeline_name TEXT NOT NULL,
                bronze_rows INTEGER NOT NULL,
                silver_rows INTEGER NOT NULL,
                quarantine_rows INTEGER NOT NULL,
                gold_rows INTEGER NOT NULL,
                dq_score REAL NOT NULL,
                status TEXT NOT NULL,
                notes TEXT DEFAULT '',
                run_at DATETIME DEFAULT CURRENT_TIMESTAMP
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


def log_etl_run(
    batch_id: str,
    pipeline_name: str,
    bronze_rows: int,
    silver_rows: int,
    quarantine_rows: int,
    gold_rows: int,
    dq_score: float,
    status: str,
    notes: str = "",
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO etl_runs (
                batch_id, pipeline_name, bronze_rows, silver_rows,
                quarantine_rows, gold_rows, dq_score, status, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                batch_id,
                pipeline_name,
                bronze_rows,
                silver_rows,
                quarantine_rows,
                gold_rows,
                dq_score,
                status,
                notes,
            ),
        )
        conn.commit()


def get_etl_runs(limit: int = 25) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT batch_id, pipeline_name, bronze_rows, silver_rows,
                   quarantine_rows, gold_rows, dq_score, status, notes, run_at
            FROM etl_runs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
