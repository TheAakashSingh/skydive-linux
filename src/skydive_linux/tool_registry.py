"""Typed, workspace-scoped tools and expiring one-time approvals."""
from __future__ import annotations
import copy,hmac,secrets,time
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from typing import Any,Callable
from uuid import uuid4
from .intelligence import analyze_project
from .repo_scan import scan_repository
from .tools.filesystem.reader import WorkspaceReader
from .desktop_runtime.accessibility import inspect_accessible_node,observe_accessibility,perform_accessible_action

@dataclass(frozen=True)
class ToolSpec:
    name:str
    description:str
    handler:Callable[...,dict[str,Any]]

class ToolRegistry:
    """Only exposes explicitly registered, bounded tools."""
    def __init__(self,workspace_roots:list[str|Path]|None=None):
        self.workspace_roots=[Path(root).expanduser().resolve(strict=True) for root in (workspace_roots or [])]
        if any(not root.is_dir() for root in self.workspace_roots):raise NotADirectoryError("Every workspace root must be a directory")
        self._tools={
            "repo.inspect":ToolSpec("repo.inspect","Read-only repository inventory and risk scan.",scan_repository),
            "repo.analyze":ToolSpec("repo.analyze","Read-only source symbol and dependency analysis.",analyze_project),
            "fs.list":ToolSpec("fs.list","List workspace directory entries.",WorkspaceReader.list_directory),
            "fs.read":ToolSpec("fs.read","Read a bounded UTF-8 workspace file with credential redaction.",WorkspaceReader.read_file),
            "fs.search":ToolSpec("fs.search","Search workspace text with credential redaction.",WorkspaceReader.search_text),
            "desktop.observe":ToolSpec("desktop.observe","Observe bounded AT-SPI roles, accessible names and safe action names.",observe_accessibility),
            "desktop.action":ToolSpec("desktop.action","Perform one user-approved AT-SPI click, press, activate or toggle action.",perform_accessible_action),
        }
    def _workspace_path(self,raw_path:str)->Path:
        if not isinstance(raw_path,str) or not raw_path.strip():raise ValueError("A workspace path is required")
        try:target=Path(raw_path).expanduser().resolve(strict=True)
        except FileNotFoundError as exc:raise NotADirectoryError(raw_path) from exc
        if not target.is_dir():raise NotADirectoryError(str(target))
        if not any(target==root or root in target.parents for root in self.workspace_roots):raise PermissionError("Path is outside configured workspace roots")
        return target
    def preview(self,name:str,arguments:dict[str,Any])->dict[str,Any]:
        if name not in self._tools:raise ValueError(f"Unknown tool: {name}")
        if not isinstance(arguments,dict):raise ValueError("Tool arguments must be an object")
        if name=="desktop.observe":
            if set(arguments)-{"max_depth","max_nodes"}:raise ValueError("Unsupported desktop observation arguments")
            depth=arguments.get("max_depth",6);nodes=arguments.get("max_nodes",300)
            if not isinstance(depth,int) or isinstance(depth,bool) or not 1<=depth<=12:raise ValueError("max_depth must be between 1 and 12")
            if not isinstance(nodes,int) or isinstance(nodes,bool) or not 1<=nodes<=2000:raise ValueError("max_nodes must be between 1 and 2000")
            normalized={"max_depth":depth,"max_nodes":nodes};risk="sensitive_observation"
        elif name=="desktop.action":
            if set(arguments)!={"node_path","action_name"}:raise PermissionError("desktop.action requires node_path and action_name only")
            node_path=arguments["node_path"];action=arguments["action_name"]
            if not isinstance(node_path,list) or not 1<=len(node_path)<=12 or any(not isinstance(i,int) or isinstance(i,bool) or not 0<=i<=1000 for i in node_path):
                raise ValueError("node_path must be a list of 1-12 child indexes")
            if not isinstance(action,str) or action.casefold() not in {"click","press","activate","toggle"}:
                raise PermissionError("Only click, press, activate, and toggle actions are supported")
            target=inspect_accessible_node(node_path)
            if action.casefold() not in target["actions"]:
                raise PermissionError("The requested action is not available on the selected desktop node")
            normalized={"node_path":list(node_path),"action_name":action.casefold(),
                        "expected_role":target["role"],"expected_name":target["name"]}
            risk="external_side_effect"
        else:
            allowed={"repo.inspect":{"path","max_file_bytes"},"repo.analyze":{"path","max_files"},
                     "fs.list":{"path","relative_path","limit"},"fs.read":{"path","relative_path"},
                     "fs.search":{"path","relative_path","query","limit"}}[name]
            if set(arguments)-allowed:raise ValueError("Tool arguments contain unsupported fields")
            root=self._workspace_path(arguments.get("path"));normalized={"path":str(root)}
            if name in {"repo.inspect","repo.analyze"}:
                option="max_file_bytes" if name=="repo.inspect" else "max_files"
                if option in arguments:
                    value=arguments[option];maximum=10_000_000 if option=="max_file_bytes" else 20_000
                    if not isinstance(value,int) or isinstance(value,bool) or not 1<=value<=maximum:raise ValueError(f"{option} is outside supported bounds")
                    normalized[option]=value
            if name in {"fs.list","fs.read","fs.search"}:
                relative=arguments.get("relative_path","." if name!="fs.read" else None)
                if relative is None:raise ValueError("relative_path is required")
                if not isinstance(relative,str):raise ValueError("relative_path must be a string")
                normalized["relative_path"]=relative;reader=WorkspaceReader(root);reader._resolve(relative)
                if name=="fs.list":
                    limit=arguments.get("limit",500)
                    if not isinstance(limit,int) or isinstance(limit,bool) or not 1<=limit<=2000:raise ValueError("limit must be between 1 and 2000")
                    normalized["limit"]=limit
                if name=="fs.search":
                    query=arguments.get("query")
                    if not isinstance(query,str) or not query or len(query)>500:raise ValueError("query must contain 1-500 characters")
                    limit=arguments.get("limit",100)
                    if not isinstance(limit,int) or isinstance(limit,bool) or not 1<=limit<=500:raise ValueError("limit must be between 1 and 500")
                    normalized.update({"query":query,"limit":limit})
            risk="read_only"
        spec=self._tools[name]
        return {"id":str(uuid4()),"tool":name,"description":spec.description,"risk":risk,"arguments":normalized}
    def execute(self,preview:dict[str,Any])->dict[str,Any]:
        if not isinstance(preview,dict) or preview.get("tool") not in self._tools:raise ValueError("Tool is no longer registered")
        name=preview["tool"];args=dict(preview.get("arguments",{}))
        if name=="desktop.observe":return observe_accessibility(**args)
        if name=="desktop.action":return perform_accessible_action(**args)
        root=self._workspace_path(args.pop("path",None))
        if name=="repo.inspect":return scan_repository(root,**args)
        if name=="repo.analyze":return analyze_project(root,**args)
        reader=WorkspaceReader(root);relative=args.pop("relative_path")
        if name=="fs.list":return reader.list_directory(relative,**args)
        if name=="fs.read":return reader.read_file(relative)
        if name=="fs.search":return reader.search_text(relative_path=relative,**args)
        raise ValueError("Tool handler is not implemented")

class InvalidApprovalToken(PermissionError):
    """Raised when an approval token is missing, invalid, or expired."""

class ApprovalGate:
    """Require explicit, expiring, one-time approval for every proposed tool call."""
    def __init__(self,registry:ToolRegistry,*,token_ttl_seconds:int=300):
        if not isinstance(token_ttl_seconds,int) or not 1<=token_ttl_seconds<=3600:raise ValueError("token_ttl_seconds must be between 1 and 3600")
        self.registry=registry;self.token_ttl_seconds=token_ttl_seconds
        self._pending:dict[str,tuple[dict[str,Any],str|None,float|None]]={};self._lock=RLock()
    def propose(self,tool:str,arguments:dict[str,Any])->dict[str,Any]:
        preview=self.registry.preview(tool,arguments)
        with self._lock:self._pending[preview["id"]]=(copy.deepcopy(preview),None,None)
        return copy.deepcopy(preview)
    def approve(self,action_id:str)->str:
        with self._lock:
            item=self._pending.get(action_id)
            if item is None:raise KeyError(action_id)
            if item[1] is not None:raise ValueError("Action has already been approved")
            token=secrets.token_urlsafe(32)
            self._pending[action_id]=(item[0],token,time.monotonic()+self.token_ttl_seconds)
            return token
    def execute(self,action_id:str,token:str,*,on_authorized:Callable[[],None]|None=None)->dict[str,Any]:
        with self._lock:
            item=self._pending.get(action_id)
            if item is None:raise KeyError(action_id)
            if item[2] is not None and time.monotonic()>item[2]:
                del self._pending[action_id];raise InvalidApprovalToken("Approval token has expired; propose the action again")
            if not item[1] or not isinstance(token,str) or not hmac.compare_digest(item[1],token):raise InvalidApprovalToken("A valid approval token is required")
            preview=copy.deepcopy(item[0]);del self._pending[action_id]
            if on_authorized is not None:on_authorized()
        return self.registry.execute(preview)
