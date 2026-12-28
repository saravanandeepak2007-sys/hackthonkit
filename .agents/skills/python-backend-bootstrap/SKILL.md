---
name: python-backend-bootstrap
description: Bootstrap an approved Python backend into a new destination using the local FastAPI or Django starter and verify startup and tests.
---

Read AGENTS.md, the approved architecture and the selected starter README. Confirm which starter matches the approved requirements and use the specified destination. Do not infer project architecture from the toolkit defaults.

Run `python scripts/new_project.py --starter fastapi-lite --destination PATH` (or django-crud). The destination must not exist. The helper copies source and lockfiles without credentials, databases, Git state or environments. Keep reusable toolkit files unchanged.

Create a local virtual environment in the new project; install requirements.lock with that interpreter. Follow its README for configuration, database initialization and tests. Never copy another project's .env. Use environment placeholders and interactive user creation; no fixed passwords.

Run the starter tests and a health/startup check. Record commands, results, remaining configuration and any deviations. External package access may need permission; do not replace this with system-wide installation. Do not commit, publish or deploy as part of bootstrap unless separately authorized.
