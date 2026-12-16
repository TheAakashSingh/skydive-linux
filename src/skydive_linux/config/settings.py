"""Validated local configuration with TOML and environment overrides."""
from __future__ import annotations
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib  # type: ignore[no-redef]
from ..ollama import _validate_host

@dataclass(frozen=True)
class Settings:
    api_host: str = "127.0.0.1"
    api_port: int = 8765
    model_provider: str = "ollama"
    model_name: str = "qwen2.5:3b"
    ollama_url: str = "http://127.0.0.1:11434"
    audit_path: str = "~/.local/state/skydive/audit.jsonl"
    task_db: str = "~/.local/state/skydive/tasks.sqlite3"
    workspace_roots: tuple[str, ...] = ()

def _section(data: dict[str, Any], name: str) -> dict[str, Any]:
    value = data.get(name, {})
    if not isinstance(value, dict):
        raise ValueError(f"Configuration section [{name}] must be a table")
    return value

def load_settings(path: str | Path | None = None) -> Settings:
    """Load TOML settings, apply environment overrides, and validate boundaries."""
    config_path = Path(path).expanduser() if path is not None else Path("~/.config/skydive/config.toml").expanduser()
    data: dict[str, Any] = {}
    if path is not None and not config_path.is_file():
        raise FileNotFoundError(str(config_path))
    if config_path.exists():
        try:
            with config_path.open("rb") as stream:
                data = tomllib.load(stream)
        except (OSError, ValueError) as exc:
            raise ValueError(f"Could not parse config file {config_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Configuration root must be a TOML table")
    api = _section(data, "api")
    models = _section(data, "models")
    workspaces = _section(data, "workspaces")
    security = _section(data, "security")
    if security.get("default_policy", "deny") != "deny":
        raise ValueError("Only the default-deny security policy is supported")
    if security.get("require_approval_for_actions", True) is not True:
        raise ValueError("Action approval cannot be disabled")
    host = os.environ.get("SKYDIVE_API_HOST", api.get("host", "127.0.0.1"))
    port_raw = os.environ.get("SKYDIVE_API_PORT", api.get("port", 8765))
    try:
        port = int(port_raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("API port must be an integer") from exc
    if not isinstance(host, str) or host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("API host must be a loopback address")
    if not 1 <= port <= 65535:
        raise ValueError("API port must be between 1 and 65535")
    provider = models.get("provider", "ollama")
    if provider != "ollama":
        raise ValueError("Only the local Ollama provider is currently supported")
    ollama_url = _validate_host(os.environ.get(
        "SKYDIVE_OLLAMA_URL", models.get("base_url", "http://127.0.0.1:11434")
    ))
    model = os.environ.get("SKYDIVE_MODEL", models.get("model", "qwen2.5:3b"))
    if not isinstance(model, str) or not model.strip() or len(model) > 200:
        raise ValueError("Model name must contain 1-200 characters")
    roots_raw = workspaces.get("allowed_roots", [])
    if not isinstance(roots_raw, list) or any(not isinstance(root, str) for root in roots_raw):
        raise ValueError("workspaces.allowed_roots must be an array of paths")
    env_roots = os.environ.get("SKYDIVE_WORKSPACES")
    if env_roots is not None:
        roots_raw = [part for part in env_roots.split(os.pathsep) if part]
    roots = []
    for raw in roots_raw:
        root = Path(raw).expanduser().resolve(strict=True)
        if not root.is_dir():
            raise NotADirectoryError(str(root))
        if str(root) not in roots:
            roots.append(str(root))
    return Settings(
        api_host=host, api_port=port, model_provider=provider,
        model_name=model.strip(), ollama_url=ollama_url,
        workspace_roots=tuple(roots),
    )
