"""Loopback-only API and local dashboard for the Skydive agent."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from importlib.resources import files
from threading import RLock
from typing import Any
from urllib.parse import urlparse
from .agent.service import AgentService
from .audit import AuditLog
from .desktop_runtime.accessibility import DesktopBackendUnavailable,observe_accessibility
from .runtime import InvalidTransition,TaskManager,TaskState
from .storage.sqlite import SQLiteTaskStore
from .tool_registry import ApprovalGate,InvalidApprovalToken,ToolRegistry

_STATIC_TYPES={"index.html":"text/html; charset=utf-8","app.js":"text/javascript; charset=utf-8","style.css":"text/css; charset=utf-8"}

class AgentHTTPServer(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=True
    def __init__(self,address:tuple[str,int],tasks:TaskManager,audit:AuditLog,
                 approvals:ApprovalGate|None=None,agent_service:AgentService|None=None):
        self.tasks,self.audit=tasks,audit
        self.approvals=approvals or ApprovalGate(ToolRegistry())
        self.agent_service=agent_service
        self.workflow_lock=RLock()
        self.action_to_task:dict[str,str]={}
        self.task_workflows:dict[str,dict[str,set[str]]]={}
        super().__init__(address,AgentRequestHandler)

class AgentRequestHandler(BaseHTTPRequestHandler):
    server:AgentHTTPServer
    def _json(self,status:int,payload:dict[str,Any])->None:
        body=json.dumps(payload,ensure_ascii=False).encode("utf-8")
        self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff");self.end_headers();self.wfile.write(body)
    def _static(self,name:str)->None:
        if name not in _STATIC_TYPES:self._json(404,{"error":"not_found"});return
        body=files("skydive_linux.ui").joinpath(name).read_bytes()
        self.send_response(200);self.send_header("Content-Type",_STATIC_TYPES[name])
        self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-cache")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers();self.wfile.write(body)
    def _body(self)->dict[str,Any]:
        try:length=int(self.headers.get("Content-Length","0"))
        except ValueError as exc:raise ValueError("Invalid Content-Length") from exc
        if length<1 or length>32768:raise ValueError("Request body must be between 1 and 32768 bytes")
        try:payload=json.loads(self.rfile.read(length))
        except (json.JSONDecodeError,UnicodeDecodeError) as exc:raise ValueError("Request body must be valid JSON") from exc
        if not isinstance(payload,dict):raise ValueError("JSON request body must be an object")
        return payload
    def _valid_local_origin(self)->bool:
        origin=self.headers.get("Origin")
        if not origin:return True
        parsed=urlparse(origin)
        return parsed.scheme in {"http","https"} and parsed.hostname in {"127.0.0.1","localhost","::1"}
    def do_GET(self)->None:
        if not self._valid_local_origin():self._json(403,{"error":"origin_not_allowed"});return
        path=urlparse(self.path).path
        if path=="/":self._static("index.html");return
        if path in {"/app.js","/style.css"}:self._static(path.lstrip("/"));return
        if path=="/health":self._json(200,{"status":"ok","service":"skydive-linux"});return
        if path=="/v1/tasks":
            self._json(200,{"tasks":[task.to_dict() for task in self.server.tasks.list()]});return
        if path.startswith("/v1/tasks/"):
            task=self.server.tasks.get(path.rsplit("/",1)[-1])
            if task is None:self._json(404,{"error":"task_not_found"})
            else:self._json(200,{"task":task.to_dict()})
            return
        self._json(404,{"error":"not_found"})
    def _register_workflow(self,task_id:str,steps:list[dict[str,Any]])->None:
        action_ids={step["id"] for step in steps}
        with self.server.workflow_lock:
            self.server.task_workflows[task_id]={"actions":action_ids,"approved":set(),"executed":set()}
            for action_id in action_ids:self.server.action_to_task[action_id]=task_id
    def _approve_action(self,action_id:str)->str:
        with self.server.workflow_lock:
            task_id=self.server.action_to_task.get(action_id)
            workflow=self.server.task_workflows.get(task_id) if task_id else None
            if workflow:
                task=self.server.tasks.get(task_id)
                if task is None or task.state is not TaskState.AWAITING_APPROVAL:
                    raise PermissionError("Task is no longer awaiting approval")
            token=self.server.approvals.approve(action_id)
            if workflow:
                workflow["approved"].add(action_id)
                if workflow["approved"]==workflow["actions"]:
                    self.server.tasks.transition(task_id,TaskState.APPROVED)
            return token
    def _execute_action(self,action_id:str,token:str)->dict[str,Any]:
        task_id=self.server.action_to_task.get(action_id)
        if task_id is None:return self.server.approvals.execute(action_id,token)
        with self.server.workflow_lock:
            workflow=self.server.task_workflows.get(task_id)
            task=self.server.tasks.get(task_id)
            if workflow is None or task is None:raise KeyError(action_id)
            if action_id not in workflow["approved"]:raise PermissionError("Approve every plan step before execution")
            if task.state not in {TaskState.APPROVED,TaskState.EXECUTING}:
                raise PermissionError("Task is not in an executable state")
            try:
                result=self.server.approvals.execute(
                    action_id,token,
                    on_authorized=(lambda:self.server.tasks.transition(task_id,TaskState.EXECUTING))
                    if task.state is TaskState.APPROVED else None,
                )
            except InvalidApprovalToken:
                # Invalid/expired tokens do not fail the task; the user can re-approve.
                raise
            except Exception as exc:
                current=self.server.tasks.get(task_id)
                if current and current.state is TaskState.EXECUTING:
                    self.server.tasks.transition(task_id,TaskState.FAILED,error=str(exc)[:500])
                raise
        with self.server.workflow_lock:
            workflow=self.server.task_workflows[task_id]
            workflow["executed"].add(action_id)
            if workflow["executed"]==workflow["actions"]:
                task=self.server.tasks.get(task_id)
                if task and task.state is TaskState.EXECUTING:
                    self.server.tasks.transition(task_id,TaskState.VERIFYING)
                    self.server.tasks.transition(task_id,TaskState.COMPLETED)
        return result
    def do_POST(self)->None:
        if not self._valid_local_origin():self._json(403,{"error":"origin_not_allowed"});return
        path=urlparse(self.path).path
        try:
            payload=self._body()
            if path=="/v1/desktop/observe":
                if payload.get("confirm") is not True:
                    raise PermissionError("Desktop observation requires explicit confirmation")
                observation=observe_accessibility(
                    max_depth=payload.get("max_depth",6),
                    max_nodes=payload.get("max_nodes",300),
                )
                self.server.audit.record("desktop.observed",details={"nodes_observed":observation["nodes_observed"]})
                self._json(200,{"observation":observation});return
            if path=="/v1/tasks":
                task=self.server.tasks.create(payload.get("prompt"))
                self.server.audit.record("task.created",task_id=task.id)
                self._json(201,{"task":task.to_dict()});return
            if path=="/v1/agent/plan":
                if self.server.agent_service is None:self._json(503,{"error":"agent_planner_not_configured"});return
                task=self.server.tasks.create(payload.get("prompt"))
                self.server.tasks.transition(task.id,TaskState.OBSERVING)
                self.server.tasks.transition(task.id,TaskState.PLANNING)
                try:
                    plan=self.server.agent_service.plan(task.prompt)
                    task=self.server.tasks.transition(task.id,TaskState.AWAITING_APPROVAL,plan=plan["steps"])
                    self._register_workflow(task.id,plan["steps"])
                except Exception as exc:
                    self.server.tasks.transition(task.id,TaskState.FAILED,error=str(exc)[:500]);raise
                self.server.audit.record("agent.plan_created",task_id=task.id,details={"step_count":len(plan["steps"])})
                self._json(201,{"task":task.to_dict(),"plan":plan});return
            if path.startswith("/v1/tasks/") and path.endswith("/cancel"):
                task_id=path.split("/")[-2]
                with self.server.workflow_lock:
                    task=self.server.tasks.transition(task_id,TaskState.CANCELLED)
                self.server.audit.record("task.cancelled",task_id=task.id)
                self._json(200,{"task":task.to_dict()});return
            if path=="/v1/actions":
                preview=self.server.approvals.propose(payload.get("tool"),payload.get("arguments",{}))
                self.server.audit.record("action.proposed",details={"action_id":preview["id"],"tool":preview["tool"]})
                self._json(201,{"action":preview});return
            if path.startswith("/v1/actions/") and path.endswith("/approve"):
                action_id=path.split("/")[-2];token=self._approve_action(action_id)
                self.server.audit.record("action.approved",details={"action_id":action_id})
                self._json(200,{"action_id":action_id,"approval_token":token});return
            if path.startswith("/v1/actions/") and path.endswith("/execute"):
                action_id=path.split("/")[-2]
                result=self._execute_action(action_id,payload.get("approval_token"))
                self.server.audit.record("action.executed",outcome="success",details={"action_id":action_id})
                self._json(200,{"action_id":action_id,"result":result});return
            self._json(404,{"error":"not_found"})
        except KeyError:self._json(404,{"error":"resource_not_found"})
        except DesktopBackendUnavailable as exc:self._json(503,{"error":str(exc)})
        except PermissionError as exc:self._json(403,{"error":str(exc)})
        except InvalidTransition as exc:self._json(409,{"error":str(exc)})
        except (ValueError,TypeError) as exc:self._json(400,{"error":str(exc)})
        except Exception:self._json(502,{"error":"agent_operation_failed"})
    def log_message(self,format:str,*args:Any)->None:return

def serve(host:str="127.0.0.1",port:int=8765,audit_path:str="~/.local/state/skydive/audit.jsonl",
          workspace_roots:list[str]|None=None,task_db:str="~/.local/state/skydive/tasks.sqlite3",
          model:str="qwen2.5:3b",ollama_url:str="http://127.0.0.1:11434")->None:
    """Start the loopback-only local API and approval dashboard."""
    if host not in {"127.0.0.1","::1","localhost"}:raise ValueError("The agent API may only bind to loopback addresses")
    store=SQLiteTaskStore(task_db);tasks=TaskManager(store);audit=AuditLog(audit_path)
    for stale in tasks.list():
        if stale.state not in {TaskState.COMPLETED,TaskState.CANCELLED,TaskState.FAILED}:
            tasks.transition(stale.id,TaskState.FAILED,error="Server restarted; in-memory approval state expired. Create a new plan.")
    registry=ToolRegistry(workspace_roots);approvals=ApprovalGate(registry)
    agent_service=AgentService(approvals,model=model,ollama_url=ollama_url)
    server=AgentHTTPServer((host,port),tasks,audit,approvals,agent_service)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();store.close()
