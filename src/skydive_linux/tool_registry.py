"""Typed, workspace-scoped read-only tools and one-time approval tokens."""
from __future__ import annotations

import hmac
import secrets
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
            "repo.inspect": ToolSpec("repo.inspect", "Read-only repository inventory and risk scan.",
                                     scan_repository),
            "repo.analyze": ToolSpec("repo.analyze", "Read-only source symbol and dependency analysis.",
                                     analyze_project),
        }

    def _workspace_path(self, raw_path: str) -> Path:
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise ValueError("A workspace path is required")
        target = Path(raw_path).expanduser().resolve(strict=True)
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
        path = self._workspace_path(arguments.get("path"))
        normalized: dict[str, Any] = {"path": str(path)}
        if name == "repo.inspect" and "max_file_bytes" in arguments:
            value = arguments["max_file_bytes"]
            if not isinstance(value, int) or isinstance(value, bool) or value < 1 or value > 10_000_000:
                raise ValueError("max_file_bytes must be an integer between 1 and 10000000")
            normalized["max_file_bytes"] = value
        if name == "repo.analyze" and "max_files" in arguments:
            value = arguments["max_files"]
            if not isinstance(value, int) or isinstance(value, bool) or value < 1 or value > 20_000:
                raise ValueError("max_files must be an integer between 1 and 20000")
            normalized["max_files"] = value
        spec = self._tools[name]
        return {"id": str(uuid4()), "tool": name, "description": spec.description,
                "risk": "read_only", "arguments": normalized}

    def execute(self, preview: dict[str, Any]) -> dict[str, Any]:
        spec = self._tools.get(preview["tool"])
        if spec is None:
            raise ValueError("Tool is no longer registered")
        arguments = dict(preview["arguments"])
        path = arguments.pop("path")
        if preview["tool"] == "repo.inspect":
            return scan_repository(path, **arguments)
        return analyze_project(path, **arguments)

            raise ValueError("Tool is no longer registered")
        return spec.handler(**preview["arguments"])


class ApprovalGate:
    """Require an explicit, one-time approval token for every proposed tool call."""

    def __init__(self, registry: ToolRegistry):
        self.registry = registry
        self._pending: dict[str, tuple[dict[str, Any], str | None]] = {}
        self._lock = RLock()

    def propose(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        preview = self.registry.preview(tool, arguments)
        with self._lock:
            self._pending[preview["id"]] = (preview, None)
        return preview

    def approve(self, action_id: str) -> str:
        with self._lock:
            item = self._pending.get(action_id)
            if item is None:
                raise KeyError(action_id)
            if item[1] is not None:
                raise ValueError("Action has already been approved")
            token = secrets.token_urlsafe(32)
            self._pending[action_id] = (item[0], token)
            return token

    def execute(self, action_id: str, token: str) -> dict[str, Any]:
        with self._lock:
            item = self._pending.get(action_id)
            if item is None:
                raise KeyError(action_id)
            if not item[1] or not isinstance(token, str) or not hmac.compare_digest(item[1], token):
                raise PermissionError("A valid approval token is required")
            preview = item[0]
            del self._pending[action_id]
        return self.registry.execute(preview)

