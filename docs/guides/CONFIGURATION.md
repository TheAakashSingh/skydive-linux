# Configuration

Skydive reads an optional TOML file from ~/.config/skydive/config.toml. An
explicit path can be supplied with --config.

Start from the example in config/skydive.example.toml. Configure only workspace
directories that the agent should be able to inspect:

\`\`\`toml
[api]
host = "127.0.0.1"
port = 8765

[models]
provider = "ollama"
base_url = "http://127.0.0.1:11434"
model = "qwen2.5:3b"

[security]
default_policy = "deny"
require_approval_for_actions = true

[workspaces]
allowed_roots = ["/home/user/projects"]
\`\`\`

Environment overrides:
- SKYDIVE_API_HOST
- SKYDIVE_API_PORT
- SKYDIVE_MODEL
- SKYDIVE_OLLAMA_URL
- SKYDIVE_WORKSPACES (use the platform path separator)

Only the local Ollama provider is currently accepted. The API host must be
loopback. The default-deny policy and action approvals cannot be disabled.
Configuration paths are local and are not sent to a cloud service.
