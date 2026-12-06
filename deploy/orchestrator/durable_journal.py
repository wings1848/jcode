"""SQLite WAL step-level Durable Execution Journal for Agent Clusters."""
import json
import sqlite3
import threading
import time
from typing import Any


class DurableJournal:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = threading.Lock()
        with self._conn() as c:
            c.execute("PRAGMA journal_mode=WAL;")
            c.execute("""
                CREATE TABLE IF NOT EXISTS steps (
                    run_id TEXT NOT NULL,
                    step_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    harness TEXT,
                    result_json TEXT,
                    updated_at REAL,
                    PRIMARY KEY (run_id, step_id)
                )
            """)

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path, timeout=15)

    def get_completed(self, run_id: str, step_id: str) -> dict[str, Any] | None:
        with self._lock, self._conn() as c:
            row = c.execute(
                "SELECT status, result_json FROM steps WHERE run_id=? AND step_id=?",
                (run_id, step_id),
            ).fetchone()
            if row and row[0] == "COMPLETED" and row[1]:
                return json.loads(row[1])
        return None

    def mark_step(self, run_id: str, step_id: str, status: str, harness: str, result: dict[str, Any] | None = None) -> None:
        with self._lock, self._conn() as c:
            c.execute(
                """INSERT INTO steps(run_id, step_id, status, harness, result_json, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(run_id, step_id) DO UPDATE SET
                     status=excluded.status, harness=excluded.harness,
                     result_json=excluded.result_json, updated_at=excluded.updated_at""",
                (run_id, step_id, status, harness, json.dumps(result) if result is not None else None, time.time()),
            )
