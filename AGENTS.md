# Hackathon Backend Toolkit

This repository holds reusable foundations, not a real hackathon project.
Four intermediate developers; Python preferred; zero additional spending;
24-hour event, 12-hour prototype target, six-hour backend/database target.
These targets require scope control and are not delivery guarantees.

## Decisions and boundaries
- Analyse requirements and compare suitable frameworks, databases and services before selecting a stack. Prefer Python-compatible, locally executable solutions.
- Use docs/RESOURCE_SELECTION.md and verify provider pricing when the decision depends on it. Never enable billing, create hosted resources or deploy automatically.
- Obtain approval for a real project's architecture before implementing it. Existing approval remains valid for work within that design.
- Reuse the tested starters; keep project-specific logic in a new project. Prefer a modular application over unnecessary microservices.
- Keep FastAPI and Django separate. Choose based on requirements, not habit.
- Preserve completed research and recorded decisions; investigate only unresolved questions.

## Implementation
- Agree on OpenAPI, JSON schemas, errors, authentication and module ownership before parallel team implementation. Do not silently change contracts.
- Validate inputs, enforce object permissions, use established security libraries, protect credentials and provide safe error responses.
- Secrets, auth sessions, .env files, virtual environments, databases and caches stay out of Git. Only synthetic fixtures belong here.
- Write meaningful happy-path, failure-path and permission tests. Report commands actually run, results, skipped checks and unresolved defects honestly.
- Work in short feature branches, assign module owners and use peer-reviewed pull requests. No commit, remote changes, push, merge or deployment without user authorization.
- Never overwrite an existing destination during bootstrap. Avoid system-wide installations or configuration changes without permission.

## Commands (from toolkit root, PowerShell)
- Setup: `python scripts/setup.py`
- Level 2 setup: `python scripts/setup_level2.py --native`
- Level 2 verification: `python scripts/verify_level2.py`
- Full verification: `python scripts/verify.py`
- FastAPI: `starters/fastapi-lite/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir starters/fastapi-lite --host 127.0.0.1 --port 8000`
- Mock server: `python mocks/server.py`
- Starter-specific commands and security limits: README.md and each starter README.

## Local skills
Use backend-resource-selector for stack selection, python-backend-bootstrap for an approved new project, api-contract-validator for API consistency, and backend-quality-review for requested quality reviews.

## Completion report
List files changed, behavior, actual tests/results, unresolved issues and architecture deviations. Distinguish local readiness from remote backups, account-switch verification and production readiness.
