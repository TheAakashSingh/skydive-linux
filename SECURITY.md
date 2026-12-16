# Security Policy

## Scope

Skydive Linux is an alpha, local-first Linux agent. Repository and filesystem tools are read-only. The optional AT-SPI adapter can observe accessible roles/names and perform a narrow set of accessible actions (click, press, activate, toggle) only after an explicit, one-time approval. Browser support is limited to allowlisted navigation and bounded text observation.

There is no arbitrary shell execution, file modification, global keyboard/mouse injection, browser form submission, download, purchase, or external messaging.

## Security controls

- The model is an untrusted planner and cannot grant itself capabilities.
- Tool names and arguments are validated against a strict registry.
- Workspace paths are checked at proposal and execution; symlink escapes are rejected.
- Sensitive filesystem paths are blocked and likely credential assignments are redacted.
- Approval tokens are one-time, expire after five minutes, and are bound to a stored preview.
- Desktop action targets are re-resolved and their role/name rechecked immediately before execution.
- The API binds to loopback only; task data and audit records remain local.
- Audit records avoid prompt contents, secret values, and screen text.

## Reporting a vulnerability

Please do not publish exploitable details in a public issue. Contact the maintainer privately through the contact options on the GitHub profile and include reproduction steps, impact, and affected versions. A response will be provided as soon as practical.

## Important limitations

This is not a completed security audit. AT-SPI names and roles can contain sensitive on-screen metadata; use desktop observation only when intended. The heuristic credential scanner can miss secrets and report false positives. Do not use it as a substitute for a dedicated secret scanner, code review, or incident response process.
