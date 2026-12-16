# Skydive Linux

[![CI](https://github.com/TheAakashSingh/skydive-linux/actions/workflows/ci.yml/badge.svg)](https://github.com/TheAakashSingh/skydive-linux/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An independent, Linux-first local agent for repository intelligence and carefully permissioned computer-use foundations.

**Project status:** Alpha, version 0.1.0. This is an independent project, not affiliated with or an official port of OpenAI or any other vendor.

## Implemented capabilities

- Read-only repository inventory, SHA-256 fingerprints, and heuristic credential-risk detection.
- Python AST symbols/import analysis and heuristic JavaScript/TypeScript references.
- Workspace-confined filesystem listing, reading, and search; sensitive paths are blocked and likely credential lines are redacted.
- Local Ollama prompt and planning adapter; no automatic cloud fallback.
- Strict JSON plan validation limited to registered read-only tools.
- One-time, expiring approvals before repository/filesystem tools execute.
- Durable SQLite task state and append-only local JSONL audit events.
- Loopback-only HTTP API and local dashboard for plan review, approvals, execution, and task history.
- Bounded AT-SPI accessibility observation and approval-gated click/press/activate/toggle actions when the system dependency is available.
- Optional Playwright browser navigation and text observation with explicit confirmation and a domain allowlist.
- Wayland/X11 session diagnostics and explicit HTTP(S) URL opening.

## Install

Python 3.10+:

\`\`\`bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
\`\`\`

Optional browser support:

\`\`\`bash
pip install -e ".[browser]"
playwright install chromium
\`\`\`

AT-SPI support requires your distribution's accessibility packages, for example on Ubuntu:

\`\`\`bash
sudo apt install python3-pyatspi at-spi2-core
\`\`\`

Depending on the Python environment, the system package may need to be made visible to the virtual environment. Accessibility actions are limited to explicitly approved accessible controls; no arbitrary typing or global input injection is provided.

## Run the local agent

Start Ollama and pull a small CPU-friendly model:

\`\`\`bash
ollama pull qwen2.5:3b
\`\`\`

Start Skydive with an explicitly allowed workspace:

\`\`\`bash
skydive serve --host 127.0.0.1 --port 8765 --workspace ~/projects
\`\`\`

Open http://127.0.0.1:8765 in your browser. Describe a repository task, review the proposed steps, approve every step, then separately execute them. The planner currently supports only read-only repository and filesystem tools.

## CLI

\`\`\`bash
skydive doctor
skydive inspect ~/projects/my-app --out report.json
skydive analyze ~/projects/my-app --out architecture.json
skydive ask "Explain this architecture" --model qwen2.5:3b
skydive observe-desktop --confirm
skydive browser-open https://example.com --allow-domain example.com --confirm
skydive open-url https://example.com --confirm
\`\`\`

## Safety model

The model is an untrusted planner, not an authority. It cannot register tools, bypass validation, or execute arbitrary commands. The current planner can propose only read-only repository and filesystem operations. Workspace paths are checked at proposal and execution time; symlink escapes are rejected. Approval tokens are single-use and expire. The API binds to loopback and persists task state locally.

No arbitrary shell execution, file writes/deletes, arbitrary typing, global keyboard/mouse injection, browser form submission, downloads, purchases, or external messaging are enabled. The desktop panel can request a bounded AT-SPI tree and propose a click/press/activate/toggle action on a named accessible control; each action requires separate approval and the target identity is rechecked before execution. AT-SPI observation may expose on-screen application metadata and should be used only when you intend that access. Browser navigation is separately allowlisted. This alpha implementation is not yet a fully autonomous computer-use agent or a security-audited release.

## Development

\`\`\`bash
pip install -e ".[dev]"
ruff check . --select F
pytest -q
\`\`\`

See [architecture](docs/ARCHITECTURE.md), [project structure](docs/PROJECT_STRUCTURE.md), [security](SECURITY.md), and [contributing](CONTRIBUTING.md).
