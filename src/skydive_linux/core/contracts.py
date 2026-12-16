"""Provider- and transport-neutral domain contracts."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

class RiskLevel(str, Enum):
    READ_ONLY = "read_only"
    REVERSIBLE_WRITE = "reversible_write"
    EXTERNAL_SIDE_EFFECT = "external_side_effect"
    DESTRUCTIVE = "destructive"

class Capability(str, Enum):
    REPOSITORY_READ = "repository.read"
    FILESYSTEM_READ = "filesystem.read"
    FILESYSTEM_WRITE = "filesystem.write"
    DESKTOP_OBSERVE = "desktop.observe"
    DESKTOP_INPUT = "desktop.input"
    BROWSER_READ = "browser.read"
    BROWSER_ACTION = "browser.action"
    PROCESS_EXEC = "process.exec"

@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]
    call_id: str = ""

@dataclass(frozen=True)
class ToolResult:
    call_id: str
    ok: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
