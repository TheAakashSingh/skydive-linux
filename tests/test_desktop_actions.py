import pytest
import skydive_linux.tool_registry as registry_module
from skydive_linux.tool_registry import ApprovalGate,ToolRegistry

def test_desktop_action_is_approval_gated_and_allowlisted(monkeypatch):
    monkeypatch.setattr(registry_module,"inspect_accessible_node",lambda path:{"role":"push button","name":"Save","actions":["click"]})
    gate=ApprovalGate(ToolRegistry())
    preview=gate.propose("desktop.action",{"node_path":[0,2,1],"action_name":"click"})
    assert preview["risk"]=="external_side_effect"
    assert preview["arguments"]["expected_name"]=="Save"
    with pytest.raises(PermissionError):
        gate.propose("desktop.action",{"node_path":[0],"action_name":"type"})
    with pytest.raises(PermissionError):
        gate.propose("desktop.action",{"node_path":[0],"action_name":"click","text":"unsafe"})
