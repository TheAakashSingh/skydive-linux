"""Read-only Linux desktop/session diagnostics."""
from __future__ import annotations
import os
import platform

def desktop_info() -> dict[str, str | bool]:
    """Return session hints without controlling the desktop or collecting screenshots."""
    session = os.environ.get("XDG_SESSION_TYPE", "unknown").lower()
    return {
        "platform": platform.platform(),
        "session_type": session,
        "wayland_detected": session == "wayland" or bool(os.environ.get("WAYLAND_DISPLAY")),
        "x11_detected": session == "x11" or bool(os.environ.get("DISPLAY")),
        "desktop_control_enabled": False,
        "note": "Diagnostics only. No mouse, keyboard, screenshot, or application control is performed.",
    }
