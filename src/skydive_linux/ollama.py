"""Optional local Ollama client using only the Python standard library."""
from __future__ import annotations
import json
import urllib.error
import urllib.request
from urllib.parse import urlparse

class OllamaError(RuntimeError):
    pass

def _validate_host(base_url: str) -> str:
    parsed=urlparse(base_url)
    if parsed.scheme not in {"http","https"} or not parsed.hostname:
        raise ValueError("Ollama URL must be an absolute HTTP(S) URL")
    if parsed.hostname not in {"localhost","127.0.0.1","::1"}:
        raise ValueError("For safety, Ollama must be addressed on localhost")
    return base_url.rstrip("/")

def generate(prompt: str, model: str="qwen2.5:3b", base_url: str="http://127.0.0.1:11434", timeout: int=120) -> str:
    """Send a prompt to a local Ollama instance; no cloud fallback is performed."""
    if not prompt.strip(): raise ValueError("prompt cannot be empty")
    url=_validate_host(base_url)+"/api/generate"
    payload=json.dumps({"model":model,"prompt":prompt,"stream":False}).encode()
    req=urllib.request.Request(url,data=payload,headers={"Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=timeout) as response:
            data=json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError,TimeoutError, OSError) as exc:
        raise OllamaError(f"Could not reach local Ollama at {base_url}: {exc}") from exc
    except (json.JSONDecodeError,UnicodeDecodeError) as exc:
        raise OllamaError("Ollama returned an invalid response") from exc
    text=data.get("response")
    if not isinstance(text,str): raise OllamaError("Ollama response did not contain generated text")
    return text
