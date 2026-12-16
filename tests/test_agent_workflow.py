import json,threading,urllib.request,urllib.error
from skydive_linux.api import AgentHTTPServer
from skydive_linux.audit import AuditLog
from skydive_linux.runtime import TaskManager,TaskState
from skydive_linux.tool_registry import ApprovalGate,ToolRegistry

class FakePlanner:
    def __init__(self,gate,root): self.gate,self.root=gate,root
    def plan(self,prompt):
        action=self.gate.propose("repo.inspect",{"path":str(self.root)})
        return {"summary":"Inspect the allowed workspace","steps":[action],"approval_required":True}

def post(base,path,payload):
    request=urllib.request.Request(base+path,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    return urllib.request.urlopen(request)

def test_planned_task_requires_approval_then_completes(tmp_path,monkeypatch):
    (tmp_path/"README.md").write_text("hello",encoding="utf-8")
    gate=ApprovalGate(ToolRegistry([tmp_path]))
    server=AgentHTTPServer(("127.0.0.1",0),TaskManager(),AuditLog(tmp_path/"audit.jsonl"),gate,FakePlanner(gate,tmp_path))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base="http://127.0.0.1:"+str(server.server_port)
    try:
        with post(base,"/v1/agent/plan",{"prompt":"inspect this project"}) as response:
            result=json.loads(response.read())
        task_id=result["task"]["id"];action_id=result["plan"]["steps"][0]["id"]
        assert result["task"]["state"]=="awaiting_approval"
        try:
            with post(base,"/v1/actions/"+action_id+"/execute",{"approval_token":"no"}) as response:
                raise AssertionError("unapproved action must not execute")
        except urllib.error.HTTPError as exc:
            assert exc.code==403
        assert server.tasks.get(task_id).state is TaskState.AWAITING_APPROVAL
    try:
        with post(base,"/v1/actions/"+action_id+"/approve",{}) as response:
            token=json.loads(response.read())["approval_token"]
        with post(base,"/v1/actions/"+action_id+"/execute",{"approval_token":token}) as response:
            assert json.loads(response.read())["result"]["summary"]["files_scanned"]==1
        assert server.tasks.get(task_id).state is TaskState.COMPLETED
    finally:
        server.shutdown();server.server_close();thread.join(timeout=2)
