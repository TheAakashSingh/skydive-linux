# Architecture

Skydive Linux is an independent project. It is not affiliated with, endorsed by, or an official port of OpenAI or any other vendor's proprietary software.

## V1 components

- **CLI**: argument parsing and JSON output.
- **Repository scanner**: read-only file inventory, SHA-256 fingerprints and heuristic secret-risk pattern detection. It does not print matched credential values.
- **Desktop diagnostics**: reads Linux session environment hints for Wayland/X11. It does not capture the screen or send input events.
- **Policy**: default-deny capability model for future interactive features.

## Trust boundaries

V1 does not execute shell commands, modify scanned files, install packages, or control desktop applications. Treat scan results as advisory, not as a complete security assessment.

## Planned, not yet implemented

Possible future adapters include AT-SPI/DBus for accessible desktop interaction, Playwright for browser automation, and optional local model integrations. Each capability must be opt-in, auditable, least-privilege, and protected by user confirmation for consequential actions.
