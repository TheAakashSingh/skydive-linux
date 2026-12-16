import json
import threading
import urllib.error
import urllib.request

import pytest

from skydive_linux.audit import AuditLog
from skydive_linux.api import AgentHTTPServer
from skydive_linux.runtime import InvalidTransition, TaskManager, TaskState


def test_task_state_machine_rejects_skipped_approval():
    manager = TaskManager()
    task = manager.create("Inspect my repository")
    with pytest.raises(InvalidTransition):
        manager.transition(task.id, TaskState.EXECUTING)


def test_task_lifecycle_and_cancel():
    manager = TaskManager()
    task = manager.create("Summarize this project")
    assert manager.transition(task.id, TaskState.OBSERVING).state is TaskState.OBSERVING
    assert manager.transition(task.id, TaskState.PLANNING).state is TaskState.PLANNING
    assert manager.transition(task.id, TaskState.AWAITING_APPROVAL).state is TaskState.AWAITING_APPROVAL
    assert manager.transition(task.id, TaskState.CANCELLED).state is TaskState.CANCELLED


def test_task_prompt_validation():
    manager = TaskManager()
    with pytest.raises(ValueError):
        manager.create(" ")
    with pytest.raises(ValueError):
        manager.create("x" * 20001)


def test_audit_log_is_jsonl_and_private(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path)
    log.record("task.created", task_id="abc")
    row = json.loads(path.read_text(encoding="utf-8"))
    assert row["event"] == "task.created"
    assert row["task_id"] == "abc"
    assert path.stat().st_mode & 0o077 == 0


def test_api_health_and_create_task(tmp_path):
    tasks = TaskManager()
    audit = AuditLog(tmp_path / "audit.jsonl")
    server = AgentHTTPServer(("127.0.0.1", 0), tasks, audit)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:" + str(server.server_port)
    try:
        with urllib.request.urlopen(base + "/health") as response:
            assert json.loads(response.read())["status"] == "ok"
        request = urllib.request.Request(
            base + "/v1/tasks",
            data=json.dumps({"prompt": "Analyze this repo"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request) as response:
            result = json.loads(response.read())
            assert response.status == 201
            assert result["task"]["state"] == "queued"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_api_requires_approval_before_repository_action(tmp_path):
    from skydive_linux.tool_registry import ApprovalGate, ToolRegistry
    (tmp_path / "app.py").write_text("class App:\n    pass\n", encoding="utf-8")
    approvals = ApprovalGate(ToolRegistry([tmp_path]))
    server = AgentHTTPServer(("127.0.0.1", 0), TaskManager(), AuditLog(tmp_path / "audit.jsonl"), approvals)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:" + str(server.server_port)
    try:
        proposal = urllib.request.Request(base + "/v1/actions", data=json.dumps({"tool": "repo.analyze", "arguments": {"path": str(tmp_path)}}).encode(), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(proposal) as response:
            action = json.loads(response.read())["action"]
        execute = urllib.request.Request(base + "/v1/actions/" + action["id"] + "/execute", data=json.dumps({"approval_token": "invalid"}).encode(), headers={"Content-Type": "application/json"}, method="POST")
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(execute)
        assert error.value.code == 403
        approval = urllib.request.Request(base + "/v1/actions/" + action["id"] + "/approve", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(approval) as response:
            token = json.loads(response.read())["approval_token"]
        execute = urllib.request.Request(base + "/v1/actions/" + action["id"] + "/execute", data=json.dumps({"approval_token": token}).encode(), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(execute) as response:
            result = json.loads(response.read())["result"]
            assert result["summary"]["source_files"] == 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)