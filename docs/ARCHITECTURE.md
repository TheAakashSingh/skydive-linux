# Architecture

Skydive Linux is an independent project, not affiliated with or endorsed by OpenAI.

## Components
- CLI: command parsing and JSON reports.
- Repository scanner: read-only file inventory, hashes and heuristic credential-risk matching.
- Intelligence engine: Python AST symbols/imports and heuristic JS/TS import references.
- Desktop adapter: session diagnostics and explicitly confirmed HTTP(S) URL opening.
- Ollama adapter: standard-library HTTP client restricted to loopback addresses; no cloud fallback.

## Safety boundaries
No arbitrary shell execution, file writes in scanned repositories, mouse/keyboard injection, screenshots or autonomous background actions are implemented. URL opening is an explicit user-requested side effect and requires --confirm. Ollama calls only local services.

## Future architecture
A future AT-SPI/DBus adapter should separate observation from action. Each action should have a typed schema, a preview, an allowlist, explicit confirmation, timeout, audit record and cancellation path. Never expose arbitrary shell execution as a model tool.
