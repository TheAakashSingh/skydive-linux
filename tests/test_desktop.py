import pytest
from skydive_linux.desktop import open_url

def test_open_url_requires_confirmation():
    with pytest.raises(PermissionError):
        open_url("https://example.com")

def test_open_url_rejects_javascript_scheme():
    with pytest.raises(ValueError):
        open_url("javascript:alert(1)",confirmed=True)
