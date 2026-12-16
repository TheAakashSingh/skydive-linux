"""Loopback-only HTTP API for health checks and task lifecycle operations."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from .audit import AuditLog
from .runtime import TaskManager


class AgentHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], tasks: TaskManager, audit: AuditLog):
        self.tasks = tasks
        self.audit = audit
        super().__init__(address, AgentRequestHandler)


class AgentRequestHandler(BaseHTTPRequestHandler):
    server: AgentHTTPServer

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("Invalid Content-Length") from exc
        if length < 1 or length > 32_768:
            raise ValueError("Request body must be between 1 and 32768 bytes")
        try:
            payload = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError("Request body must be valid JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("JSON request body must be an object")
        return payload

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/health":
            self._json(200, {"status": "ok", "service": "skydive-linux"})
            return
        if path == "/v1/tasks":
            self._json(200, {"tasks": [task.to_dict() for task in self.server.tasks.list()]})
            return
        if path.startswith("/v1/tasks/"):
            task = self.server.tasks.get(path.rsplit("/", 1)[-1])
            if task is None:
                self._json(404, {"error": "task_not_found"})
            else:
                self._json(200, {"task": task.to_dict()})
            return
        self._json(404, {"error": "not_found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            payload = self._body()
            if path == "/v1/tasks":
                task = self.server.tasks.create(payload.get("prompt"))
                self.server.audit.record("task.created", task_id=task.id)
                self._json(201, {"task": task.to_dict()})
                return
            if path.startswith("/v1/tasks/") and path.endswith("/cancel"):
                task_id = path.split("/")[-2]
                task = self.server.tasks.transition(task_id, __import__(
                    "skydive_linux.runtime", fromlist=["TaskState"]).TaskState.CANCELLED)
                self.server.audit.record("task.cancelled", task_id=task.id)
                self._json(200, {"task": task.to_dict()})
                return
            self._json(404, {"error": "not_found"})
        except KeyError:
            self._json(404, {"error": "task_not_found"})
        except (ValueError, TypeError) as exc:
            self._json(400, {"error": str(exc)})
        except Exception as exc:
            from .runtime import InvalidTransition
            if isinstance(exc, InvalidTransition):
                self._json(409, {"error": str(exc)})
            else:
                self._json(500, {"error": "internal_error"})

    def log_message(self, format: str, *args: Any) -> None:
        return


def serve(host: str = "127.0.0.1", port: int = 8765,
          audit_path: str = "~/.local/state/skydive/audit.jsonl") -> None:
    """Start the local API. Non-loopback binds are deliberately rejected."""
    if host not in {"127.0.0.1", "::1", "localhost"}:
        raise ValueError("The agent API may only bind to loopback addresses")
    tasks = TaskManager()
    audit = AuditLog(audit_path)
    server = AgentHTTPServer((host, port), tasks, audit)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
