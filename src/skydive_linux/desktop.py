"""Linux desktop diagnostics and explicitly confirmed URL opening."""
from __future__ import annotations
import importlib.util
import os
import platform
import socket
import webbrowser
from urllib.parse import urlparse

def _port_available(host:str,port:int,timeout:float=0.4)->bool:
    try:
        with socket.create_connection((host,port),timeout=timeout):
            return True
    except OSError:
        return False

def desktop_info()->dict[str,str|bool]:
    session=os.environ.get("XDG_SESSION_TYPE","unknown").lower()
    try:
        import pyatspi  # type: ignore[import-not-found]  # noqa: F401
        atspi_available=True
    except Exception:
        atspi_available=False
    return {
        "platform":platform.platform(),
        "python_version":platform.python_version(),
        "session_type":session,
        "wayland_detected":session=="wayland" or bool(os.environ.get("WAYLAND_DISPLAY")),
        "x11_detected":session=="x11" or bool(os.environ.get("DISPLAY")),
        "atspi_available":atspi_available,
        "accessible_actions_available":atspi_available,
        "playwright_available":importlib.util.find_spec("playwright") is not None,
        "ollama_local_port_available":_port_available("127.0.0.1",11434),
        "global_input_injection_enabled":False,
        "note":"AT-SPI accessible actions require explicit approval. No unrestricted global keyboard/mouse injection is enabled.",
    }

def open_url(url:str,confirmed:bool=False)->bool:
    """Open a validated HTTP(S) URL only after explicit caller confirmation."""
    parsed=urlparse(url)
    if parsed.scheme not in {"http","https"} or not parsed.hostname:
        raise ValueError("Only absolute http:// or https:// URLs are allowed")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URLs containing embedded credentials are not allowed")
    if not confirmed:
        raise PermissionError("Opening a URL requires explicit confirmation (use --confirm)")
    return bool(webbrowser.open(url,new=2))
