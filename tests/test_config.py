import pytest
from skydive_linux.config.settings import load_settings

def test_defaults_are_local_and_default_deny(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    settings = load_settings(tmp_path / "missing.toml")
    assert settings.api_host == "127.0.0.1"
    assert settings.model_provider == "ollama"
    assert settings.workspace_roots == ()

def test_config_rejects_public_api_bind(tmp_path):
    config = tmp_path / "config.toml"
    config.write_text('[api]\nhost = "0.0.0.0"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="loopback"):
        load_settings(config)

def test_config_rejects_disabling_approval(tmp_path):
    config = tmp_path / "config.toml"
    config.write_text('[security]\nrequire_approval_for_actions = false\n', encoding="utf-8")
    with pytest.raises(ValueError, match="cannot be disabled"):
        load_settings(config)

def test_config_resolves_workspace_roots(tmp_path):
    workspace = tmp_path / "projects"
    workspace.mkdir()
    config = tmp_path / "config.toml"
    config.write_text('[workspaces]\nallowed_roots = ["' + str(workspace) + '"]\n', encoding="utf-8")
    assert load_settings(config).workspace_roots == (str(workspace.resolve()),)
