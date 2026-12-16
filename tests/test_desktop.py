import pytest
from skydive_linux.desktop import desktop_info,open_url

def test_open_url_requires_confirmation():
    with pytest.raises(PermissionError):
        open_url("https://example.com")

def test_open_url_rejects_javascript_scheme():
    with pytest.raises(ValueError):
        open_url("javascript:alert(1)",confirmed=True)

def test_open_url_rejects_embedded_credentials():
    with pytest.raises(ValueError,match="credentials"):
        open_url("https://user:password@example.com",confirmed=True)

def test_doctor_reports_capability_boundaries(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE","wayland")
    info=desktop_info()
    assert info["wayland_detected"] is True
    assert info["global_input_injection_enabled"] is False
    assert "python_version" in info
