# Skydive Linux

[![CI](https://github.com/TheAakashSingh/skydive-linux/actions/workflows/ci.yml/badge.svg)](https://github.com/TheAakashSingh/skydive-linux/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

**An independent, Linux-first toolkit for safe repository inspection and desktop diagnostics.**

Skydive Linux is an independent open-source project. It is not affiliated with, endorsed by, or an official port of OpenAI or any other vendor's proprietary software.

> **Status:** Early alpha (0.1.0). V1 focuses on read-only repository inventory, heuristic credential-risk detection, and Wayland/X11 session diagnostics. Interactive computer control and AI-agent execution are not implemented.

## What it does today

- Inventory UTF-8 files in a project directory and calculate SHA-256 fingerprints.
- Flag a small set of likely credential patterns without printing matched values.
- Skip common generated directories and oversized or binary files.
- Report basic Linux desktop/session hints for Wayland and X11.
- Keep shell execution, desktop input and file writes disabled by default.

## Install

Requires Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install .
```

For development:

```bash
pip install -e ".[dev]"
pytest -q
ruff check .
```

## Quick start

Check the current Linux session:

```bash
skydive doctor
```

Inspect a project without modifying it:

```bash
skydive inspect ~/your-project --out report.json
```

Limit the maximum size of an individual file:

```bash
skydive inspect ~/your-project --max-file-bytes 500000
```

## Safety and privacy

- The scanner is read-only; it does not change files in the target repository.
- Matched credential values are never included in findings.
- No shell commands are executed by the application.
- No screenshots, keyboard events, mouse events, or app-control actions are performed.
- Reports include file paths and hashes; review them before sharing because paths can reveal local information.

The credential scanner is heuristic, not a full secret scanner or security audit. False positives and false negatives are possible. See [SECURITY.md](SECURITY.md).

## Roadmap

- [x] Read-only repository inventory
- [x] Heuristic credential-risk pattern scan
- [x] Linux Wayland/X11 session diagnostics
- [x] Default-deny capability policy
- [ ] Pluggable repository intelligence (AST and dependency analysis)
- [ ] Optional local model integration
- [ ] Accessible desktop integration via AT-SPI/DBus
- [ ] Browser automation adapter with explicit user approval
- [ ] Auditable action plans and confirmation gates

Roadmap items are plans, not current capabilities.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please keep changes least-privilege and include tests.

## License

MIT. See [LICENSE](LICENSE).

## Project identity

The name is provisional and used for this independent project. This repository does not claim affiliation with any similarly named product or organization.
