import threading
import urllib.request
from skydive_linux.api import AgentHTTPServer
from skydive_linux.audit import AuditLog
from skydive_linux.runtime import TaskManager

def test_dashboard_assets_are_served_with_security_headers(tmp_path):
    server=AgentHTTPServer(("127.0.0.1",0),TaskManager(),AuditLog(tmp_path/"audit.jsonl"))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base="http://127.0.0.1:"+str(server.server_port)
    try:
        with urllib.request.urlopen(base+"/") as response:
            html=response.read().decode()
            assert "Skydive Linux" in html
            assert "Content-Security-Policy" in response.headers
        with urllib.request.urlopen(base+"/app.js") as response:
            assert "v1/agent/plan" in response.read().decode()
    finally:
        server.shutdown();server.server_close();thread.join(timeout=2)
