import pytest
from skydive_linux.tools.filesystem.reader import WorkspaceReader

def test_workspace_reader_lists_and_reads(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "readme.md").write_text("hello world", encoding="utf-8")
    reader = WorkspaceReader(tmp_path)
    assert reader.list_directory()["entries"][0]["name"] == "docs"
    assert reader.read_file("docs/readme.md")["content"] == "hello world"
    assert reader.search_text("hello")["matches"][0]["line"] == 1

def test_workspace_reader_rejects_traversal_and_absolute_paths(tmp_path):
    reader = WorkspaceReader(tmp_path)
    with pytest.raises(PermissionError):
        reader.read_file("../outside.txt")
    with pytest.raises(PermissionError):
        reader.read_file("/etc/passwd")

def test_workspace_reader_rejects_symlink_escape(tmp_path):
    outside = tmp_path.parent / "private-outside.txt"
    outside.write_text("private", encoding="utf-8")
    link = tmp_path / "escape.txt"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("symlinks unavailable")
    reader = WorkspaceReader(tmp_path)
    with pytest.raises(PermissionError):
        reader.read_file("escape.txt")

def test_workspace_reader_enforces_size_limit(tmp_path):
    (tmp_path / "large.txt").write_text("x" * 100, encoding="utf-8")
    reader = WorkspaceReader(tmp_path, max_read_bytes=50)
    with pytest.raises(ValueError, match="exceeds"):
        reader.read_file("large.txt")
