import pytest
from skydive_linux.ollama import _validate_host

def test_ollama_rejects_remote_host():
    with pytest.raises(ValueError):
        _validate_host("https://example.com")

def test_ollama_accepts_local_host():
    assert _validate_host("http://127.0.0.1:11434")=="http://127.0.0.1:11434"
