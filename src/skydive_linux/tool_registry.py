"""Typed, workspace-scoped read-only tools and expiring one-time approvals."""
from __future__ import annotations

import copy
import hmac
import secrets
import time
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from typing import Any, Callable
from uuid import uuid4

from .intelligence import analyze_project
from .repo_scan import scan_repository

@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    handler: Callable[..., dict[str, Any]]

class ToolRegistry:
    """Only exposes explicitly registered tools inside configured workspace roots."""

    def __init__(self, workspace_roots: list[str | Path] | None = None):
        self.workspace_roots = [Path(root).expanduser().resolve(strict=True)
                                for root in (workspace_roots or [])]
        if any(not root.is_dir() for root in self.workspace_roots):
            raise NotADirectoryError("Every workspace root must be a directory")
        self._tools = {
            "repo.inspect": ToolSpec("repo.inspect", "Read-only repository inventory and risk scan.", scan_repository),
            "repo.analyze": ToolSpec("repo.analyze", "Read-only source symbol and dependency analysis.", analyze_project),
        }

    def _workspace_path(self, raw_path: str) -> Path:
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise ValueError("A workspace path is required")
        try:
            target = Path(raw_path).expanduser().resolve(strict=True)
        except FileNotFoundError as exc:
            raise NotADirectoryError(raw_path) from exc
        if not target.is_dir():
            raise NotADirectoryError(str(target))
        if not any(target == root or root in target.parents for root in self.workspace_roots):
            raise PermissionError("Path is outside configured workspace roots")
        return target

    def preview(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name not in self._tools:
            raise ValueError(f"Unknown tool: {name}")
        if not isinstance(arguments, dict) or set(arguments) - {"path", "max_file_bytes", "max_files"}:
            raise ValueError("Tool arguments contain unsupported fields")
        if name == "repo.inspect" and "max_files" in arguments:
            raise ValueError("max_files is not supported by repo.inspect")
        if name == "repo.analyze" and "max_file_bytes" in arguments:
            raise ValueError("max_file_bytes is not supported by repo.analyze")
        path = self._workspace_path(arguments.get("path"))
        normalized: dict[str, Any] = {"path": str(path)}
        if name == "repo.inspect" and "max_file_bytes" in arguments:
            value = arguments["max_file_bytes"]
            if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 10_000_000:
                raise ValueError("max_file_bytes must be an integer between 1 and 10000000")
            normalized["max_file_bytes"] = value
        if name == "repo.analyze" and "max_files" in arguments:
            value = arguments["max_files"]
            if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 20_000:
                raise ValueError("max_files must be an integer between 1 and 20000")
            normalized["max_files"] = value
        spec = self._tools[name]
        return {"id": str(uuid4()), "tool": name, "description": spec.description,
                "risk": "read_only", "arguments": normalized}

    def execute(self, preview: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(preview, dict) or preview.get("tool") not in self._tools:
            raise ValueError("Tool is no longer registered")
        # Re-resolve the path at execution time; workspace membership can change
        # between proposal and approval.
        arguments = dict(preview.get("arguments", {}))
        path = self._workspace_path(arguments.pop("path", None))
        if preview["tool"] == "repo.inspect":
            return scan_repository(path, **arguments)
        return analyze_project(path, **arguments)

class ApprovalGate:
    """Require explicit, expiring, one-time approval for every proposed tool call."""

    def __init__(self, registry: ToolRegistry, *, token_ttl_seconds: int = 300):
        if not isinstance(token_ttl_seconds, int) or not 1 <= token_ttl_seconds <= 3600:
            raise ValueError("token_ttl_seconds must be between 1 and 3600")
        self.registry = registry
        self.token_ttl_seconds = token_ttl_seconds
        self._pending: dict[str, tuple[dict[str, Any], str | None, float | None]] = {}
        self._lock = RLock()

    def propose(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        preview = self.registry.preview(tool, arguments)
        with self._lock:
            self._pending[preview["id"]] = (copy.deepcopy(preview), None, None)
        return copy.deepcopy(preview)

    def approve(self, action_id: str) -> str:
        with self._lock:
            item = self._pending.get(action_id)
            if item is None:
                raise KeyError(action_id)
            if item[1] is not None:
                raise ValueError("Action has already been approved")
            token = secrets.token_urlsafe(32)
            expires_at = time.monotonic() + self.token_ttl_seconds
            self._pending[action_id] = (item[0], token, expires_at)
            return token

    def execute(self, action_id: str, token: str) -> dict[str, Any]:
        with self._lock:
            item = self._pending.get(action_id)
            if item is None:
                raise KeyError(action_id)
            if item[2] is not None and time.monotonic() > item[2]:
                del self._pending[action_id]
                raise PermissionError("Approval token has expired; propose the action again")
            if not item[1] or not isinstance(token, str) or not hmac.compare_digest(item[1], token):
                raise PermissionError("A valid approval token is required")
            preview = copy.deepcopy(item[0])
            del self._pending[action_id]
        return self.registry.execute(preview)
