import json
import pytest
from skydive_linux.repo_scan import scan_repository

def test_scans_files_and_redacts_secret_value(tmp_path):
    (tmp_path / "app.py").write_text('API_KEY = "1234567890abcdef123456"\n', encoding="utf-8")
    result = scan_repository(tmp_path)
    assert result["summary"]["files_scanned"] == 1
    assert result["summary"]["risk_findings"] == 1
    assert "1234567890abcdef123456" not in json.dumps(result)

def test_ignores_git_and_node_modules(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("ignored", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "pkg.js").write_text("ignored", encoding="utf-8")
    (tmp_path / "README.md").write_text("hello", encoding="utf-8")
    result = scan_repository(tmp_path)
    assert [item["path"] for item in result["files"]] == ["README.md"]

def test_rejects_missing_directory(tmp_path):
    with pytest.raises(NotADirectoryError):
        scan_repository(tmp_path / "missing")

def test_rejects_non_positive_file_limit(tmp_path):
    with pytest.raises(ValueError):
        scan_repository(tmp_path, 0)
