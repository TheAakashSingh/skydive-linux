import pytest
from skydive_linux.tool_registry import ApprovalGate,ToolRegistry
def test_fs_tools_are_read_only_and_require_approval(tmp_path):
    (tmp_path/"README.md").write_text("hello world",encoding="utf-8")
    gate=ApprovalGate(ToolRegistry([tmp_path]))
    preview=gate.propose("fs.read",{"path":str(tmp_path),"relative_path":"README.md"})
    token=gate.approve(preview["id"])
    result=gate.execute(preview["id"],token)
    assert result["content"]=="hello world"
def test_fs_tool_blocks_sensitive_paths(tmp_path):
    (tmp_path/".env").write_text("SECRET=do-not-read",encoding="utf-8")
    gate=ApprovalGate(ToolRegistry([tmp_path]))
    with pytest.raises(PermissionError):
        gate.propose("fs.read",{"path":str(tmp_path),"relative_path":".env"})
def test_fs_tool_search_redacts_credential_assignments(tmp_path):
    (tmp_path/"config.py").write_text('API_KEY = "abcdefghijklmnop123456"\n',encoding="utf-8")
    gate=ApprovalGate(ToolRegistry([tmp_path]))
    preview=gate.propose("fs.search",{"path":str(tmp_path),"query":"API_KEY"})
    token=gate.approve(preview["id"])
    result=gate.execute(preview["id"],token)
    assert "abcdefghijklmnop123456" not in str(result)
