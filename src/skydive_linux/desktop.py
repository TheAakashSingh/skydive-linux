"""Conservative Linux desktop adapter: diagnostics plus confirmed URL opening."""
from __future__ import annotations
import os
import platform
import webbrowser
from urllib.parse import urlparse

def desktop_info() -> dict[str, str | bool]:
    session=os.environ.get("XDG_SESSION_TYPE","unknown").lower()
    return {"platform":platform.platform(),"session_type":session,
      "wayland_detected":session=="wayland" or bool(os.environ.get("WAYLAND_DISPLAY")),
      "x11_detected":session=="x11" or bool(os.environ.get("DISPLAY")),
      "desktop_control_enabled":False,
      "note":"V1 supports diagnostics and explicit URL opening only; no arbitrary mouse/keyboard injection."}

def open_url(url: str, confirmed: bool=False) -> bool:
    """Open a validated HTTP(S) URL only after explicit caller confirmation."""
    parsed=urlparse(url)
    if parsed.scheme not in {"http","https"} or not parsed.hostname:
        raise ValueError("Only absolute http:// or https:// URLs are allowed")
    if not confirmed:
        raise PermissionError("Opening a URL requires explicit confirmation (use --confirm)")
    return bool(webbrowser.open(url,new=2))
