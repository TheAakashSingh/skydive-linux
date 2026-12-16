# Development workflow
1. Create and activate a virtual environment.
2. Install pip install -e '.[dev]'.
3. Run ruff check . --select F and pytest -q.
4. Add unit tests for pure logic and security regression tests for permission boundaries.
5. Keep optional integrations behind explicit extras and feature flags.
6. Update architecture/status docs with subsystem changes.

Normal CI remains headless, local-first, and deterministic.