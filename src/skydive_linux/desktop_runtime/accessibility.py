"""Bounded AT-SPI observation and explicit accessible-action execution."""
from __future__ import annotations
from typing import Any

class DesktopBackendUnavailable(RuntimeError):
    """Raised when the required desktop accessibility backend is unavailable."""

SAFE_ACTIONS={"click","press","activate","toggle"}

def _load_pyatspi():
    try:
        import pyatspi  # type: ignore[import-not-found]
        return pyatspi
    except ImportError as exc:
        raise DesktopBackendUnavailable(
            "AT-SPI is unavailable. Install your distribution's python3-pyatspi package "
            "and ensure the desktop accessibility bus is running."
        ) from exc

def _role(node:Any)->str:
    try:return str(node.getRoleName() or "unknown")
    except Exception:return "unknown"

def _name(node:Any)->str:
    try:return str(node.getName() or "")
    except Exception:return ""

def _actions(node:Any)->list[str]:
    try:
        interface=node.queryAction()
        count=int(interface.nActions)
        return [str(interface.getName(index)).casefold() for index in range(min(count,20))]
    except Exception:return []

def _node_at_path(desktop:Any,node_path:list[int])->Any:
    if not isinstance(node_path,list) or not 1<=len(node_path)<=12:
        raise ValueError("node_path must contain between 1 and 12 child indexes")
    node=desktop
    for index in node_path:
        if not isinstance(index,int) or isinstance(index,bool) or not 0<=index<=1000:
            raise ValueError("node_path indexes must be integers between 0 and 1000")
        try:node=node.getChildAtIndex(index)
        except Exception as exc:raise ValueError("Accessible node path could not be resolved") from exc
        if node is None:raise ValueError("Accessible node path no longer exists")
    return node

def observe_accessibility(*,max_depth:int=6,max_nodes:int=300,max_text_chars:int=500)->dict[str,Any]:
    """Return a bounded accessibility tree; never read text values from controls."""
    if not 1<=max_depth<=12 or not 1<=max_nodes<=2000:raise ValueError("Observation bounds are outside supported limits")
    if not 50<=max_text_chars<=2000:raise ValueError("max_text_chars must be between 50 and 2000")
    pyatspi=_load_pyatspi()
    desktop=pyatspi.Registry.getDesktop(0);visited=0
    def walk(node:Any,depth:int,path:list[int])->dict[str,Any]|None:
        nonlocal visited
        if visited>=max_nodes:return None
        visited+=1;role=_role(node);name=_name(node)
        secure="password" in role.casefold() or "secure" in role.casefold()
        item={"path":path,"role":role[:100],"name":"[REDACTED]" if secure else name[:max_text_chars],
              "actions":[a for a in _actions(node) if a in SAFE_ACTIONS],"children":[]}
        if depth>=max_depth:return item
        try:count=min(int(node.getChildCount()),max_nodes-visited)
        except Exception:count=0
        for index in range(count):
            try:
                child=node.getChildAtIndex(index)
                if child is not None:
                    result=walk(child,depth+1,path+[index])
                    if result is not None:item["children"].append(result)
            except Exception:continue
            if visited>=max_nodes:break
        return item
    roots=[]
    try:count=min(int(desktop.getChildCount()),max_nodes)
    except Exception:count=0
    for index in range(count):
        try:
            child=desktop.getChildAtIndex(index)
            if child is not None:
                result=walk(child,0,[index])
                if result is not None:roots.append(result)
        except Exception:continue
        if visited>=max_nodes:break
    return {"backend":"at-spi","nodes_observed":visited,"truncated":visited>=max_nodes,
            "roots":roots,"privacy":"Accessible names and roles only; password/secure names are redacted and text values are never collected."}

def inspect_accessible_node(node_path:list[int])->dict[str,Any]:
    """Resolve a node and return a minimal identity for approval-time binding."""
    pyatspi=_load_pyatspi();node=_node_at_path(pyatspi.Registry.getDesktop(0),node_path)
    role=_role(node);name=_name(node)
    if "password" in role.casefold() or "secure" in role.casefold():
        raise PermissionError("Password or secure controls cannot be targeted")
    return {"role":role[:100],"name":name[:200],"actions":[a for a in _actions(node) if a in SAFE_ACTIONS]}

def perform_accessible_action(node_path:list[int],action_name:str,expected_role:str,expected_name:str)->dict[str,Any]:
    """Invoke one allowlisted AT-SPI action on the exact user-approved node."""
    if not isinstance(action_name,str) or action_name.casefold() not in SAFE_ACTIONS:
        raise PermissionError("Only click, press, activate, and toggle actions are supported")
    pyatspi=_load_pyatspi();desktop=pyatspi.Registry.getDesktop(0)
    node=_node_at_path(desktop,node_path);role=_role(node);name=_name(node)
    if "password" in role.casefold() or "secure" in role.casefold():
        raise PermissionError("Actions on password or secure controls are blocked")
    if role[:100] != expected_role or name[:200] != expected_name:
        raise PermissionError("The desktop target changed after preview; observe and propose the action again")
    try:interface=node.queryAction();count=int(interface.nActions)
    except Exception as exc:raise ValueError("Accessible node does not expose actions") from exc
    for index in range(min(count,20)):
        try:current=str(interface.getName(index)).casefold()
        except Exception:continue
        if current==action_name.casefold() and current in SAFE_ACTIONS:
            if not interface.doAction(index):
                raise RuntimeError("The desktop application declined the accessible action")
            return {"performed":True,"action":current,"target":{"role":role[:100],"name":name[:200]},"node_path":node_path}
    raise PermissionError("The requested action is not available on this accessible node")
