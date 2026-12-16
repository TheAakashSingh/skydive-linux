"""Read-only repository inventory and heuristic credential-risk scan."""
from __future__ import annotations
import hashlib
import re
from pathlib import Path
from typing import Any

IGNORED_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", "dist", "build"}
SECRET_PATTERNS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "generic_api_key_assignment": re.compile(r"""(?i)(api[_-]?key|secret|access[_-]?token)\s*[:=]\s*['"][A-Za-z0-9_\-]{16,}['"]"""),
    "aws_access_key_id": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
}

def _inside_root(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=True).relative_to(root)
        return True
    except (OSError, ValueError):
        return False

def scan_repository(root: str | Path, max_file_bytes: int = 1_000_000) -> dict[str, Any]:
    """Inventory UTF-8 files and flag likely secrets without exposing matched values."""
    if not isinstance(max_file_bytes, int) or isinstance(max_file_bytes, bool) or not 1 <= max_file_bytes <= 10_000_000:
        raise ValueError("max_file_bytes must be an integer between 1 and 10000000")
    try:
        base = Path(root).expanduser().resolve(strict=True)
    except FileNotFoundError as exc:
        raise NotADirectoryError(f"Repository path does not exist: {root}") from exc
    if not base.is_dir():
        raise NotADirectoryError(f"Repository path is not a directory: {base}")
    files: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    extensions: dict[str, int] = {}
    total_bytes = 0
    for path in sorted(base.rglob("*")):
        if not _inside_root(path, base) or not path.is_file():
            continue
        try:
            if any(part in IGNORED_DIRS for part in path.relative_to(base).parts):
                continue
            size = path.stat().st_size
            if size > max_file_bytes:
                continue
            raw = path.read_bytes()
            content = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        rel = path.relative_to(base).as_posix()
        ext = path.suffix.lower() or "[no extension]"
        extensions[ext] = extensions.get(ext, 0) + 1
        total_bytes += size
        files.append({"path": rel, "bytes": size, "sha256": hashlib.sha256(raw).hexdigest()})
        for line_no, line in enumerate(content.splitlines(), start=1):
            for rule, pattern in SECRET_PATTERNS.items():
                if pattern.search(line):
                    findings.append({"path": rel, "line": line_no, "rule": rule, "severity": "high"})
    return {
        "schema_version": 1,
        "root": str(base),
        "summary": {"files_scanned": len(files), "total_bytes": total_bytes, "extensions": dict(sorted(extensions.items())), "risk_findings": len(findings)},
        "files": files,
        "findings": findings,
        "limitations": [
            "Heuristic scan only; false positives and false negatives are possible.",
            "Ignored directories, symlinks escaping the root, and oversized files are not scanned.",
            "No files are modified and detected secret values are never included in the report.",
        ],
    }
