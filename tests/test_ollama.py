import json
import pytest
from skydive_linux.ollama import OllamaError,_validate_host,generate

class FakeResponse:
    def __init__(self,payload):self.payload=payload
    def __enter__(self):return self
    def __exit__(self,*args):return None
    def read(self,size=-1):return self.payload[:size]

def test_ollama_rejects_remote_host():
    with pytest.raises(ValueError):_validate_host("https://example.com")

def test_ollama_accepts_local_host():
    assert _validate_host("http://127.0.0.1:11434")=="http://127.0.0.1:11434"

def test_generate_uses_json_mode_and_local_endpoint(monkeypatch):
    seen={}
    def fake_open(request,timeout):
        seen["url"]=request.full_url
        seen["payload"]=json.loads(request.data)
        seen["timeout"]=timeout
        return FakeResponse(b'{"response":"{\\\\"summary\\\\":\\\\"ok\\\\",\\\\"steps\\\\":[]}"}')
    monkeypatch.setattr("urllib.request.urlopen",fake_open)
    result=generate("plan",output_format="json")
    assert result.startswith("{")
    assert seen["url"]=="http://127.0.0.1:11434/api/generate"
    assert seen["payload"]["format"]=="json"

def test_generate_rejects_oversized_prompt():
    with pytest.raises(ValueError):generate("x"*100001)
