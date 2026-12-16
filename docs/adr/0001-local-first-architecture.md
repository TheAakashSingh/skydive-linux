# ADR 0001: Local-first architecture
- Status: Accepted
- Decision: Default runtime and inference operate locally; Ollama is the first provider.
- Context: Linux desktop and modest CPU-only hardware are primary targets.
- Consequences: No mandatory GPU/cloud dependencies. Optional remote providers must be explicit.