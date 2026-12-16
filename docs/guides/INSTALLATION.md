# Installation

Python 3.10+:

\`\`\`bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
skydive doctor
\`\`\`

## Optional browser adapter

\`\`\`bash
pip install -e ".[browser]"
playwright install chromium
\`\`\`

The browser adapter is disabled unless explicitly invoked. It requires a
domain allowlist and confirmation for navigation.

## Optional desktop accessibility

On Ubuntu, install the system accessibility components:

\`\`\`bash
sudo apt install python3-pyatspi at-spi2-core
\`\`\`

A virtual environment may not see Ubuntu's system Python packages unless
created with system site packages or configured accordingly. AT-SPI observation
is read-only and requires explicit confirmation.

## Start local service

\`\`\`bash
ollama pull qwen2.5:3b
skydive serve --host 127.0.0.1 --port 8765 --workspace ~/projects
\`\`\`

Open http://127.0.0.1:8765. Add only workspace directories that Skydive
should be allowed to inspect. Task state and audit history are stored under
~/.local/state/skydive/ by default.


## Configuration

Copy the example configuration:

\`\`\`bash
mkdir -p ~/.config/skydive
cp config/skydive.example.toml ~/.config/skydive/config.toml
\`\`\`

Edit workspaces.allowed_roots to include only the project directories Skydive
may inspect. Then run:

\`\`\`bash
skydive serve --config ~/.config/skydive/config.toml
\`\`\`

Environment overrides:
- SKYDIVE_API_HOST and SKYDIVE_API_PORT (loopback host only).
- SKYDIVE_MODEL and SKYDIVE_OLLAMA_URL.
- SKYDIVE_WORKSPACES (path-separated workspace roots).

The default-deny policy and mandatory action approvals cannot be disabled.
