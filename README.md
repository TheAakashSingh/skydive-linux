# Skydive Linux

[![CI](https://github.com/TheAakashSingh/skydive-linux/actions/workflows/ci.yml/badge.svg)](https://github.com/TheAakashSingh/skydive-linux/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An independent, Linux-first toolkit for repository intelligence, local AI and cautious desktop actions.

**Project status:** Alpha, version 0.1.0. Not affiliated with, endorsed by, or an official port of OpenAI or any other vendor's proprietary software.

## Current capabilities
- Read-only repository inventory and SHA-256 fingerprints.
- Heuristic credential-risk patterns that never print matched values.
- Python AST symbols/import analysis and heuristic JS/TS import references.
- Wayland/X11 session diagnostics.
- Confirmed HTTP(S) URL opening only; no arbitrary input injection.
- Optional Ollama prompt support restricted to localhost, with no cloud fallback.

## Install
Python 3.10+:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install .
```
Development:
```bash
pip install -e ".[dev]"
pytest -q
ruff check .
```

## Commands
```bash
skydive doctor
skydive inspect ~/your-project --out report.json
skydive analyze ~/your-project --out architecture.json
skydive open-url https://example.com --confirm
skydive ask "Summarize the architecture report" --model qwen2.5:3b
```

Ollama must be installed and running locally at `http://127.0.0.1:11434`. Pull a model separately, e.g. `ollama pull qwen2.5:3b`. Skydive does not call a cloud model.

## Safety
Scanning is read-only. URL opening requires the explicit `--confirm` flag. Ollama is restricted to loopback hosts. No shell command execution, arbitrary keyboard/mouse control, screenshot capture, or background agent loop is implemented. Treat all analysis as advisory, not a full security audit.

## Roadmap
- [x] Repository inventory and heuristic secret-risk scan
- [x] Python AST symbol/import inventory
- [x] Wayland/X11 diagnostics
- [x] Confirmed URL opening
- [x] Local Ollama prompt adapter
- [ ] Full JavaScript/TypeScript AST via Tree-sitter
- [ ] AT-SPI accessible UI inspection and separately permissioned actions
- [ ] Auditable multi-step agent plans and user approval gates

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [SECURITY.md](SECURITY.md), and [CONTRIBUTING.md](CONTRIBUTING.md). MIT License.
