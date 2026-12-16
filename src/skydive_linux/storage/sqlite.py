"""SQLite persistence for task state. Uses local files with restrictive permissions."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..runtime import Task

class SQLiteTaskStore:
    """Small durable task store; no network database or telemetry."""

    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.path.exists() and self.path.is_symlink():
            raise ValueError("Task database must not be a symbolic link")
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(self.path, timeout=10, check_same_thread=False)
        self._connection.execute("PRAGMA journal_mode=WAL")
        self._connection.execute("PRAGMA synchronous=FULL")
        self._connection.execute("PRAGMA foreign_keys=ON")
        self._connection.execute(
            "CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
        )
        self._connection.commit()
        self._secure_permissions()

    def _secure_permissions(self) -> None:
        try:
            self.path.chmod(0o600)
            wal = Path(str(self.path) + "-wal")
            shm = Path(str(self.path) + "-shm")
            if wal.exists():
                wal.chmod(0o600)
            if shm.exists():
                shm.chmod(0o600)
        except OSError:
            pass

    def save_task(self, task: "Task") -> None:
        payload = json.dumps(task.to_dict(), ensure_ascii=False, separators=(",", ":"))
        with self._lock:
            self._connection.execute(
                "INSERT INTO tasks(id,payload) VALUES(?,?) "
                "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
                (task.id, payload),
            )
            self._connection.commit()
            self._secure_permissions()

    def load_tasks(self) -> list["Task"]:
        from ..runtime import Task
        with self._lock:
            rows = self._connection.execute("SELECT payload FROM tasks").fetchall()
        result = []
        for (payload,) in rows:
            value = json.loads(payload)
            result.append(Task.from_dict(value))
        return result

    def close(self) -> None:
        with self._lock:
            self._connection.close()
