"""Optional local Ollama client using only the Python standard library."""
from __future__ import annotations
import json
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlparse

class OllamaError(RuntimeError):
    pass

def _validate_host(base_url:str)->str:
    parsed=urlparse(base_url)
    if parsed.scheme not in {"http","https"} or not parsed.hostname:
        raise ValueError("Ollama URL must be an absolute HTTP(S) URL")
    if parsed.hostname not in {"localhost","127.0.0.1","::1"}:
        raise ValueError("For safety, Ollama must be addressed on localhost")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Ollama URL must not contain embedded credentials")
    return base_url.rstrip("/")

def generate(prompt:str,model:str="qwen2.5:3b",base_url:str="http://127.0.0.1:11434",
             timeout:int=120,output_format:str|dict[str,Any]|None=None)->str:
    """Send a bounded prompt to local Ollama; optional JSON mode; no cloud fallback."""
    if not isinstance(prompt,str) or not prompt.strip():raise ValueError("prompt cannot be empty")
    if len(prompt)>100_000:raise ValueError("prompt exceeds 100000 characters")
    if not isinstance(model,str) or not model.strip() or len(model)>200:raise ValueError("model name must contain 1-200 characters")
    if not isinstance(timeout,int) or isinstance(timeout,bool) or not 1<=timeout<=600:raise ValueError("timeout must be between 1 and 600 seconds")
    if output_format is not None and output_format!="json" and not isinstance(output_format,dict):
        raise ValueError("output_format must be 'json' or a JSON schema object")
    url=_validate_host(base_url)+"/api/generate"
    payload={"model":model,"prompt":prompt,"stream":False}
    if output_format is not None:payload["format"]=output_format
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=timeout) as response:
            raw=response.read(1_000_001)
            if len(raw)>1_000_000:raise OllamaError("Ollama response exceeded the 1 MB limit")
            data=json.loads(raw.decode("utf-8"))
    except OllamaError:
        raise
    except (urllib.error.URLError,TimeoutError,OSError) as exc:
        raise OllamaError(f"Could not reach local Ollama at {base_url}: {exc}") from exc
    except (json.JSONDecodeError,UnicodeDecodeError) as exc:
        raise OllamaError("Ollama returned an invalid response") from exc
    text=data.get("response")
    if not isinstance(text,str):raise OllamaError("Ollama response did not contain generated text")
    return text
