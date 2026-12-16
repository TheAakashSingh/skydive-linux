# Project structure

This document defines the intended boundaries of the Skydive Linux codebase.
The folder layout is established; several subsystem directories are scaffolds
whose implementations will be added in subsequent milestones.

\`\`\`text
skydive-linux/
├── .github/                 # CI, issue templates, contribution automation
├── assets/                  # Diagrams, icons, approved demo media
├── benchmarks/              # CPU, memory, latency and model benchmarks
├── config/                  # Safe example configuration templates
├── deploy/
│   └── systemd/              # Future opt-in user service
├── docs/
│   ├── adr/                  # Architecture decision records
│   ├── architecture/         # Subsystem maps and diagrams
│   ├── development/          # Contributor/developer workflow
│   ├── guides/               # Install, Ollama, security, desktop guides
│   └── security/             # Threat model and security notes
├── examples/                 # Safe usage examples
├── scripts/                  # Maintainer and release scripts
├── src/skydive_linux/
│   ├── agent/                # Task lifecycle and agent loop
│   ├── api_layer/            # HTTP API transport boundary
│   ├── browser/              # Browser sessions and Playwright adapter
│   ├── config/               # Typed application configuration
│   ├── core/                 # Domain types, events and interfaces
│   ├── desktop_runtime/      # Wayland, X11, AT-SPI and portal adapters
│   ├── models/               # Ollama and provider-neutral model gateway
│   ├── observability/        # Audit, logs and tracing
│   ├── orchestration/        # Observe-plan-approve-execute-verify flow
│   ├── plugins/              # Capability-scoped extensions
│   ├── security/             # Policy, permissions and secret redaction
│   ├── storage/              # SQLite and persistence adapters
│   ├── tools/
│   │   ├── browser/          # Browser tools
│   │   ├── desktop/          # Desktop tools
│   │   ├── filesystem/       # Workspace file tools
│   │   ├── repository/       # Repository intelligence
│   │   └── shell/            # Reserved, constrained process boundary
│   └── utils/                # Dependency-light shared helpers
├── tests/
│   ├── e2e/                  # Opt-in real desktop/browser tests
│   ├── integration/          # API, storage and adapter tests
│   ├── security/             # Permission and policy regression tests
│   └── unit/                 # Fast isolated tests
├── ui/
│   └── dashboard/            # Future local web dashboard
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
├── README.md
└── SECURITY.md
\`\`\`

## Architectural boundaries

- **Core** contains domain contracts and must not depend on infrastructure.
- **Agent and orchestration** coordinate tasks; the model does not own policy.
- **Models** produce suggestions and structured outputs, never direct side effects.
- **Tools** are typed, registered, bounded and capability-scoped.
- **Security** authorizes every operation independently of model output.
- **Desktop and browser** are separate adapters with platform-specific controls.
- **Storage and observability** persist task state and audit events locally.
- **UI** is an API client and has no privileged execution path.

## Migration rule

The current alpha has working modules at the package root (for example
\`api.py\`, \`desktop.py\`, \`runtime.py\`, and \`tool_registry.py\`). They remain
in place during this structure-only milestone to preserve imports and CLI
compatibility. Each module will move into its subsystem package in a separate,
tested change with compatibility shims where required.

## Status convention

A directory existing does not mean its subsystem is implemented. Each
subsystem README describes its responsibility and current boundary. The
canonical implementation status is tracked in the top-level README and
[architecture overview](ARCHITECTURE.md).
