# Release readiness checklist

A release is permitted only when every applicable item is verified and documented.

## Automated quality

- [ ] CI passes on Python 3.10, 3.11, 3.12, and 3.13.
- [ ] Unit, integration, and security tests pass.
- [ ] Wheel and source distribution build successfully.
- [ ] Package metadata and wheel contents are inspected.
- [ ] Dependency and license review is complete.
- [ ] No secrets or private fixtures are committed.

## Security

- [ ] Workspace traversal and symlink escape tests pass.
- [ ] Approval expiry, replay, wrong-token, and target-change tests pass.
- [ ] Local API origin and loopback binding checks pass.
- [ ] Audit logs contain no prompt bodies, credentials, or screen text.
- [ ] Threat model and security policy reflect the shipped features.
- [ ] Independent security review completed for any new side-effect capability.

## Linux integration

- [ ] Ubuntu Wayland manual test completed.
- [ ] Ubuntu X11 manual test completed.
- [ ] AT-SPI behavior tested with at least two common desktop applications.
- [ ] Optional Playwright Chromium test completed.
- [ ] CPU-only Ollama test completed with a documented supported model.
- [ ] Startup, shutdown, restart recovery, and permission denial tested.

## Release operations

- [ ] README, installation guide, changelog, and architecture status updated.
- [ ] Version numbers agree in pyproject.toml and package __init__.py.
- [ ] Release notes include limitations and migration notes.
- [ ] Git tag and GitHub release created from the verified commit.
- [ ] Install-from-wheel smoke test completed on a clean environment.

The current repository is alpha and does not yet satisfy this checklist. Do not create a stable release until the remaining platform and security checks are complete.
