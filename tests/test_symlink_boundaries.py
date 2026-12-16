import pytest
from skydive_linux.repo_scan import scan_repository
from skydive_linux.intelligence import analyze_project

def test_scanners_do_not_follow_symlinks_outside_workspace(tmp_path):
    root = tmp_path / "workspace"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    (outside / "secret.py").write_text("API_KEY = 'abcdefghijklmnop123456'\n", encoding="utf-8")
    try:
        (root / "escape.py").symlink_to(outside / "secret.py")
        (root / "escape-dir").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks are unavailable on this platform")
    scan = scan_repository(root)
    analysis = analyze_project(root)
    assert scan["summary"]["files_scanned"] == 0
    assert analysis["summary"]["source_files"] == 0
