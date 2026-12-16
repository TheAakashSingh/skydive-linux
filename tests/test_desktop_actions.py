import pytest
from skydive_linux.tool_registry import ApprovalGate,ToolRegistry

def test_desktop_action_is_approval_gated_and_allowlisted():
    gate=ApprovalGate(ToolRegistry())
    preview=gate.propose("desktop.action",{"node_path":[0,2,1],"action_name":"click"})
    assert preview["risk"]=="external_side_effect"
    with pytest.raises(PermissionError):
        gate.propose("desktop.action",{"node_path":[0],"action_name":"type"})
    with pytest.raises(PermissionError):
        gate.propose("desktop.action",{"node_path":[0],"action_name":"click","text":"unsafe"})
