import json,threading,urllib.request,urllib.error
from skydive_linux.api import AgentHTTPServer
from skydive_linux.audit import AuditLog
from skydive_linux.runtime import TaskManager

def test_desktop_observation_endpoint_requires_explicit_confirmation(tmp_path,monkeypatch):
    import skydive_linux.api as api_module
    monkeypatch.setattr(api_module,"observe_accessibility",lambda **kwargs:{"nodes_observed":1,"roots":[],"privacy":"redacted"})
    server=AgentHTTPServer(("127.0.0.1",0),TaskManager(),AuditLog(tmp_path/"audit.jsonl"))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base="http://127.0.0.1:"+str(server.server_port)
    try:
        request=urllib.request.Request(base+"/v1/desktop/observe",data=json.dumps({"confirm":False}).encode(),headers={"Content-Type":"application/json"},method="POST")
        try:urllib.request.urlopen(request)
        except urllib.error.HTTPError as exc:assert exc.code==403
        request=urllib.request.Request(base+"/v1/desktop/observe",data=json.dumps({"confirm":True}).encode(),headers={"Content-Type":"application/json"},method="POST")
        with urllib.request.urlopen(request) as response:
            assert json.loads(response.read())["observation"]["nodes_observed"]==1
    finally:
        server.shutdown();server.server_close();thread.join(timeout=2)
