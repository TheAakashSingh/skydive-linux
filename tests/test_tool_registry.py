import pytest
from skydive_linux.tool_registry import ApprovalGate, ToolRegistry


def test_repository_tool_requires_approval_and_token_is_single_use(tmp_path):
    (tmp_path / "main.py").write_text("def hello():\n    return 'world'\n", encoding="utf-8")
    gate = ApprovalGate(ToolRegistry([tmp_path]))
    preview = gate.propose("repo.analyze", {"path": str(tmp_path)})
    assert preview["risk"] == "read_only"
    with pytest.raises(PermissionError):
        gate.execute(preview["id"], "not-a-token")
    token = gate.approve(preview["id"])
    result = gate.execute(preview["id"], token)
    assert result["summary"]["source_files"] == 1
    with pytest.raises(KeyError):
        gate.execute(preview["id"], token)


def test_repository_tool_rejects_paths_outside_workspace(tmp_path):
    allowed = tmp_path / "allowed"
    outside = tmp_path / "outside"
    allowed.mkdir()
    outside.mkdir()
    gate = ApprovalGate(ToolRegistry([allowed]))
    with pytest.raises(PermissionError):
        gate.propose("repo.inspect", {"path": str(outside)})


def test_registry_rejects_unknown_tools_and_extra_arguments(tmp_path):
    gate = ApprovalGate(ToolRegistry([tmp_path]))
    with pytest.raises(ValueError):
        gate.propose("shell.exec", {"command": "id"})
    with pytest.raises(ValueError):
        gate.propose("repo.inspect", {"path": str(tmp_path), "command": "id"})
