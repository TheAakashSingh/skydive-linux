"""Workspace-confined, read-only filesystem inspection helpers."""
from __future__ import annotations

from pathlib import Path
from typing import Any

IGNORED = {".git", ".venv", "venv", "node_modules", "__pycache__", ".cache"}

class WorkspaceReader:
    """Read-only file access that rejects symlink escapes and oversized content."""

    def __init__(self, workspace_root: str | Path, *, max_read_bytes: int = 1_000_000):
        self.root = Path(workspace_root).expanduser().resolve(strict=True)
        if not self.root.is_dir():
            raise NotADirectoryError(str(self.root))
        if not 1 <= max_read_bytes <= 10_000_000:
            raise ValueError("max_read_bytes must be between 1 and 10000000")
        self.max_read_bytes = max_read_bytes

    def _resolve(self, relative_path: str | Path, *, must_exist: bool = True) -> Path:
        candidate = Path(relative_path)
        if candidate.is_absolute():
            raise PermissionError("Absolute paths are not accepted; use a workspace-relative path")
        if any(part == ".." for part in candidate.parts):
            raise PermissionError("Parent-directory traversal is not allowed")
        unresolved = self.root / candidate
        try:
            target = unresolved.resolve(strict=must_exist)
        except FileNotFoundError as exc:
            raise FileNotFoundError(str(relative_path)) from exc
        try:
            target.relative_to(self.root)
        except ValueError as exc:
            raise PermissionError("Path resolves outside the configured workspace") from exc
        return target

    def list_directory(self, relative_path: str = ".", *, limit: int = 500) -> dict[str, Any]:
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 2000:
            raise ValueError("limit must be between 1 and 2000")
        directory = self._resolve(relative_path)
        if not directory.is_dir():
            raise NotADirectoryError(str(relative_path))
        entries = []
        for path in sorted(directory.iterdir(), key=lambda item: item.name.lower()):
            if path.name in IGNORED:
                continue
            try:
                resolved = path.resolve(strict=True)
                resolved.relative_to(self.root)
                is_dir = resolved.is_dir()
                is_file = resolved.is_file()
                if not (is_dir or is_file):
                    continue
                entries.append({"name": path.name, "type": "directory" if is_dir else "file",
                                "size_bytes": resolved.stat().st_size if is_file else None})
            except (OSError, ValueError):
                continue
            if len(entries) >= limit:
                break
        return {"path": str(directory.relative_to(self.root)), "entries": entries,
                "truncated": len(entries) == limit}

    def read_file(self, relative_path: str) -> dict[str, Any]:
        target = self._resolve(relative_path)
        if not target.is_file():
            raise ValueError("Requested path is not a regular file")
        size = target.stat().st_size
        if size > self.max_read_bytes:
            raise ValueError(f"File exceeds the {self.max_read_bytes}-byte read limit")
        try:
            content = target.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Only UTF-8 text files can be read") from exc
        return {"path": str(target.relative_to(self.root)), "size_bytes": size, "content": content}

    def search_text(self, query: str, *, relative_path: str = ".", limit: int = 100) -> dict[str, Any]:
        if not isinstance(query, str) or not query or len(query) > 500:
            raise ValueError("query must contain 1-500 characters")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        base = self._resolve(relative_path)
        if not base.is_dir():
            raise NotADirectoryError(str(relative_path))
        matches = []
        for path in sorted(base.rglob("*")):
            if any(part in IGNORED for part in path.relative_to(self.root).parts):
                continue
            try:
                resolved = path.resolve(strict=True)
                resolved.relative_to(self.root)
                if not resolved.is_file() or resolved.stat().st_size > self.max_read_bytes:
                    continue
                text = resolved.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError, ValueError):
                continue
            for line_no, line in enumerate(text.splitlines(), 1):
                if query.casefold() in line.casefold():
                    matches.append({"path": str(path.relative_to(self.root)), "line": line_no,
                                    "text": line[:500]})
                    if len(matches) >= limit:
                        return {"matches": matches, "truncated": True}
        return {"matches": matches, "truncated": False}
