# Initial threat model

## Assets
User files/repositories, desktop and browser sessions, prompts/task context, audit history, approval tokens, and configuration secrets.

## Trust boundaries
- Model output and repository content are untrusted.
- Tool arguments are independently validated.
- Workspace roots constrain repository/filesystem tools.
- Desktop and browser adapters are separate capability domains.
- Local API binds to loopback only.

## Baseline controls
Default deny, least privilege, per-action approval, secret redaction, bounded output, and no arbitrary shell execution or unrestricted input injection. This is an initial document, not a completed security audit.