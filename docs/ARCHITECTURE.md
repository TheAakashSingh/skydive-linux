# Skydive Linux — System Architecture

Skydive Linux is an independent, Linux-first computer-use and repository-intelligence project. It is not affiliated with, endorsed by, or an official port of OpenAI or any other vendor's proprietary software.

This document describes the target architecture. **A component marked Planned is a design target, not a feature that is already implemented.**

## 1. Design goals

1. Linux-native support for Wayland and X11.
2. Local-first inference through Ollama; optional remote providers can be added behind an explicit provider interface.
3. Observe, plan, request approval, act, and verify — never let a model directly execute arbitrary commands.
4. Least privilege, auditable actions, predictable cancellation, and safe failure.
5. Modular interfaces so desktop backends, models, and repository analyzers can evolve independently.

## 2. High-level system

```mermaid
flowchart TB
    U[User] --> UI[CLI / Local Web UI]
    UI --> API[Local Agent API]
    API --> ORCH[Agent Orchestrator]
    ORCH --> POLICY[Policy and Approval Gate]
    ORCH --> CTX[Context and Task State]
    ORCH --> LLM[Model Gateway]
    LLM --> OLLAMA[Ollama Local Runtime]
    LLM -. optional .-> CLOUD[Remote Model Provider]
    ORCH --> TOOLS[Typed Tool Registry]
    TOOLS --> REPO[Repository Intelligence]
    TOOLS --> DESKTOP[Desktop Adapter]
    TOOLS --> BROWSER[Browser Adapter]
    TOOLS --> FS[Workspace File Adapter]
    DESKTOP --> AT[AT-SPI / DBus]
    DESKTOP --> X11[X11 Backend]
    DESKTOP --> PORTAL[Wayland Portals]
    BROWSER --> PW[Playwright]
    ORCH --> AUDIT[Append-only Action Audit]
    POLICY --> AUDIT
```

## 3. Runtime layers

### A. Experience layer

- **CLI (Implemented):** `doctor`, `inspect`, `analyze`, `open-url`, and `ask`.
- **Local web UI (Planned):** task timeline, screenshot/observation viewer, proposed-action review, approvals, and audit history.
- **Local API (Implemented, foundation):** loopback-only standard-library HTTP service (`skydive serve`) for health and task lifecycle endpoints. No public bind by default. Task state is currently in memory.

### B. Orchestration layer (Foundation implemented; agent loop planned)

A deterministic, thread-safe task state machine owns each task (implemented). The autonomous observe/plan/approve/execute/verify loop is still planned. Current task records are in-memory and are not durable across restarts. Target lifecycle:

`IDLE → OBSERVE → PLAN → APPROVAL_REQUIRED → EXECUTE → VERIFY → COMPLETE`

Any step can transition to `CANCELLED` or `FAILED`. A model may propose a plan, but only the orchestrator can submit typed actions to the policy gate. The model never receives unrestricted shell access.

### C. Model gateway

- **Ollama adapter (Implemented):** standard-library HTTP client restricted to localhost; no automatic cloud fallback.
- **Provider interface (Planned):** normalized chat, structured output, model metadata, timeout and cancellation.
- **Context builder (Planned):** sends only task-relevant snippets and redacts likely secrets before inference.
- Model output is untrusted input. Validate it against strict schemas before it can become a proposed action.

### D. Task lifecycle and approval

- **Task lifecycle (Foundation implemented):** guarded state transitions and task cancellation; no automatic model planning yet.
- **Approval gate (Implemented):** typed, workspace-scoped repository tools require a one-time approval token before execution.

### E. Tool registry

Every tool has a stable name, JSON input schema, risk class, timeout, required permission, and structured result schema.

| Tool family | Responsibility | Status |
|---|---|---|
| Repository scanner | File inventory, hashes, heuristic secret detection | Implemented |
| Source intelligence | Python AST; heuristic JS/TS references | Implemented |
| Desktop diagnostics | Detect session and environment | Implemented |
| Local task API | Loopback health and in-memory task lifecycle endpoints | Implemented (foundation) |
| Audit log | Owner-only append-only JSONL event log | Implemented (foundation) |
| Repository tool registry | Workspace-scoped inspect/analyze tools with approval tokens | Implemented (foundation) |
| URL opening | Explicitly confirmed HTTP(S) navigation | Implemented |
| Accessible UI tree | Read application accessibility tree | Planned |
| Desktop actions | Click/type/scroll through permissioned backend | Planned |
| Browser automation | DOM-first browser tasks through Playwright | Planned |
| Workspace edits | Patch preview, diff, approval, atomic write | Planned |

## 4. Linux desktop architecture

Desktop support is an adapter boundary, not a single global automation library.

### Wayland

Preferred observation and interaction path:
1. AT-SPI accessibility tree for application semantics.
2. Desktop portals / XDG RemoteDesktop and ScreenCast interfaces where supported and user-authorized.
3. Application-specific DBus interfaces where stable and documented.

Wayland intentionally restricts global input injection and screen capture. Do not bypass compositor security or silently switch to privileged input tools.

### X11

Use AT-SPI first for semantic interaction. A separately permissioned X11 backend may be considered for pointer/keyboard actions where the user session allows it. It must be disabled by default and auditable.

### Shared desktop contract

```text
observe() -> Observation
propose(Action) -> ActionPreview
authorize(ActionPreview, UserApproval) -> ApprovalToken
execute(Action, ApprovalToken) -> ActionResult
verify(ExpectedState) -> VerificationResult
cancel(TaskId) -> CancelResult
```

Observations should include timestamp, application/window identity where available, source backend, and confidence. Actions must have bounded parameters and timeouts. Sensitive fields should be masked.

## 5. Repository intelligence architecture

Pipeline:

1. Discover repository root and ignore rules.
2. Inventory files with size/count limits.
3. Detect languages and project manifests.
4. Parse supported languages using AST/parser adapters.
5. Build symbol, import, dependency and entry-point indexes.
6. Generate architecture summaries with source references.
7. Run optional heuristic checks and report confidence/limitations.

Planned analyzers:
- Python: standard-library AST initially; optional type-aware tooling later.
- JavaScript/TypeScript: Tree-sitter or TypeScript compiler API (planned; current JS/TS pass is heuristic).
- Dependency manifests: package.json/lockfiles, pyproject.toml/requirements, Cargo.toml, go.mod.
- Graph output: modules, imports, entry points and dependency edges.

Never execute project code during static analysis. Treat repository contents as untrusted data and defend against symlink escapes, oversized files, and prompt injection in source comments/docs.

## 6. Safety, permissions and audit

Default-deny capability classes:

- `read_repo`: read within an explicitly selected workspace.
- `read_accessibility_tree`: observe UI semantics.
- `capture_screen`: user-authorized screenshot/session portal.
- `desktop_input`: click/type/scroll; approval required per action or bounded batch.
- `open_external_url`: explicit confirmation.
- `write_workspace`: show patch/diff and require approval.
- `run_process`: not available to the model in the initial architecture. If ever introduced, use fixed executable allowlists, argument schemas, sandboxing and separate approval.

Audit records should capture task ID, action type, target, approval, timestamps, outcome and verification result. Never log passwords, tokens, full secret values, or unnecessary screen content.

## 7. Deployment topology

Default single-user topology:

- Agent API bound to `127.0.0.1` only.
- Ollama bound to localhost.
- SQLite task/audit store with restrictive file permissions.
- Workspace roots explicitly selected by the user.
- No inbound network listener, telemetry, or remote control by default.

A future multi-device mode would require authenticated transport, device pairing, scoped credentials, encrypted communication, revocation, and a threat model before implementation.

## 8. Current implementation vs roadmap

**Implemented in the repository today**
- Read-only file inventory and heuristic credential-risk scan.
- Python AST symbol/import inventory.
- Heuristic JavaScript/TypeScript reference scan.
- Wayland/X11 environment diagnostics.
- Explicitly confirmed HTTP(S) URL opening.
- Localhost-only Ollama prompt adapter.
- Default-deny policy object and tests.
- Loopback-only HTTP API for task creation, retrieval, listing and cancellation.
- Workspace-scoped read-only repository actions behind one-time approval tokens.
- Thread-safe task state machine with validated transitions.
- Append-only JSONL audit log with owner-only permissions.

**Planned**
- Durable SQLite task/audit store and richer task API.
- Agent planning/execution loop and verification engine.
- Accessibility-backed desktop observation and permissioned actions.
- Playwright browser adapter and local web dashboard.
- AT-SPI accessibility observation.
- Portal-based Wayland capture and remote-desktop actions.
- Permissioned X11 interaction adapter.
- Playwright browser automation.
- Tree-sitter JavaScript/TypeScript parsing.
- Task state machine, approval UI, audit database and verification loop.
- Signed/tagged releases and reproducible packaging.

The roadmap must only be marked complete after code, automated tests, and platform-specific manual validation exist.
