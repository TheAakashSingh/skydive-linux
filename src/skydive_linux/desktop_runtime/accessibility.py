"""Read-only AT-SPI accessibility observation with bounded output."""
from __future__ import annotations

from typing import Any

class DesktopBackendUnavailable(RuntimeError):
    """Raised when the required desktop accessibility backend is unavailable."""

def observe_accessibility(*, max_depth: int = 6, max_nodes: int = 300,
                          max_text_chars: int = 500) -> dict[str, Any]:
    """Return a bounded accessibility tree; password and secure fields are redacted."""
    if not 1 <= max_depth <= 12 or not 1 <= max_nodes <= 2000:
        raise ValueError("Observation bounds are outside supported limits")
    if not 50 <= max_text_chars <= 2000:
        raise ValueError("max_text_chars must be between 50 and 2000")
    try:
        import pyatspi  # type: ignore[import-not-found]
    except ImportError as exc:
        raise DesktopBackendUnavailable(
            "AT-SPI is unavailable. Install your distribution's python3-pyatspi package "
            "and ensure the desktop accessibility bus is running."
        ) from exc

    desktop = pyatspi.Registry.getDesktop(0)
    visited = 0

    def walk(node: Any, depth: int) -> dict[str, Any] | None:
        nonlocal visited
        if visited >= max_nodes:
            return None
        visited += 1
        try:
            role = str(node.getRoleName() or "unknown")
        except Exception:
            role = "unknown"
        try:
            name = str(node.getName() or "")
        except Exception:
            name = ""
        secure = "password" in role.casefold() or "secure" in role.casefold()
        item: dict[str, Any] = {
            "role": role[:100],
            "name": name[:max_text_chars],
            "text": "[REDACTED]" if secure else "",
            "children": [],
        }
        if depth >= max_depth:
            return item
        try:
            count = min(int(node.getChildCount()), max_nodes - visited)
        except Exception:
            count = 0
        for index in range(count):
            try:
                child = node.getChildAtIndex(index)
                if child is None:
                    continue
                child_item = walk(child, depth + 1)
                if child_item is not None:
                    item["children"].append(child_item)
            except Exception:
                continue
            if visited >= max_nodes:
                break
        return item

    roots = []
    try:
        count = min(int(desktop.getChildCount()), max_nodes)
    except Exception:
        count = 0
    for index in range(count):
        try:
            child = desktop.getChildAtIndex(index)
            if child is not None:
                result = walk(child, 0)
                if result is not None:
                    roots.append(result)
        except Exception:
            continue
        if visited >= max_nodes:
            break
    return {
        "backend": "at-spi",
        "nodes_observed": visited,
        "truncated": visited >= max_nodes,
        "roots": roots,
        "privacy": "Password/secure-role nodes are redacted; text values are not collected.",
    }
