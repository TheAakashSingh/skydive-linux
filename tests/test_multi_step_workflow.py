import json
import threading
import urllib.error
import urllib.request

import pytest

from skydive_linux.api import AgentHTTPServer
from skydive_linux.audit import AuditLog
from skydive_linux.runtime import TaskManager, TaskState
from skydive_linux.tool_registry import ApprovalGate, ToolRegistry

class TwoStepPlanner:
    def __init__(self, gate, root):
        self.gate, self.root = gate, root
    def plan(self, prompt):
        first = self.gate.propose("repo.inspect", {"path": str(self.root)})
        second = self.gate.propose("repo.analyze", {"path": str(self.root)})
        return {"summary": "Inspect and analyze", "steps": [first, second]}

def post(base, path, payload):
    request = urllib.request.Request(
        base + path, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    return urllib.request.urlopen(request)

def test_all_plan_steps_must_be_approved_before_any_execution(tmp_path):
    (tmp_path / "app.py").write_text("class App:\n    pass\n", encoding="utf-8")
    gate = ApprovalGate(ToolRegistry([tmp_path]))
    audit = tmp_path.parent / (tmp_path.name + "-audit.jsonl")
    server = AgentHTTPServer(
        ("127.0.0.1", 0), TaskManager(), AuditLog(audit),
        gate, TwoStepPlanner(gate, tmp_path),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:" + str(server.server_port)
    try:
        with post(base, "/v1/agent/plan", {"prompt": "inspect and analyze"}) as response:
            plan = json.loads(response.read())
        task_id = plan["task"]["id"]
        first, second = [step["id"] for step in plan["plan"]["steps"]]
        with post(base, "/v1/actions/" + first + "/approve", {}) as response:
            token1 = json.loads(response.read())["approval_token"]
        assert server.tasks.get(task_id).state is TaskState.AWAITING_APPROVAL
        with pytest.raises(urllib.error.HTTPError) as error:
            post(base, "/v1/actions/" + first + "/execute", {"approval_token": token1})
        assert error.value.code == 403
        with post(base, "/v1/actions/" + second + "/approve", {}) as response:
            token2 = json.loads(response.read())["approval_token"]
        assert server.tasks.get(task_id).state is TaskState.APPROVED
        with post(base, "/v1/actions/" + first + "/execute", {"approval_token": token1}):
            pass
        assert server.tasks.get(task_id).state is TaskState.EXECUTING
        with post(base, "/v1/actions/" + second + "/execute", {"approval_token": token2}):
            pass
        assert server.tasks.get(task_id).state is TaskState.COMPLETED
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
