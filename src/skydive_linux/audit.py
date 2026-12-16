"""Append-only, local JSONL audit log with restrictive file permissions."""
from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class AuditLog:
    """Write structured audit events without storing prompts or secret values."""

    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser()
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            fd = os.open(self.path, os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600)
            os.close(fd)
        else:
            self.path.chmod(0o600)

    def record(self, event: str, *, task_id: str | None = None,
               outcome: str = "info", details: dict[str, Any] | None = None) -> None:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "task_id": task_id,
            "outcome": outcome,
            "details": details or {},
        }
        line = json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n"
        with self._lock:
            fd = os.open(self.path, os.O_APPEND | os.O_WRONLY)
            try:
                os.write(fd, line.encode("utf-8"))
            finally:
                os.close(fd)
