# Hackathon Backend Development Toolkit

Local, team-controlled resources for four Python developers, a zero-additional-cost budget, a six-hour backend target and a twelve-hour prototype target. This is preparation material, not an approved architecture for a real project.

For a local two-user dashboard or a modular FastAPI export, follow the [Level 4 Phase 1 guide](docs/LEVEL4_PHASE1.md). Start with a preview. See [Level 4 integrations, feature packs and measured rehearsals](docs/LEVEL4_WORKFLOWS.md). The optional Alembic rehearsal passed in a disposable environment. Any installation still requires separate approval.

## Start here (PowerShell)

```powershell
# Run from the toolkit root (currently D:\hackathon-backend-kit).
python scripts/setup.py
python scripts/verify.py
```

Setup creates/reuses separate `.venv` directories under each starter and installs exact versions from `requirements.lock`. No activation script, system-wide package installation or execution-policy change is needed. First installation needs package-index access; already-installed starters run without GitHub or cloud access. Tested platform: Windows x64, Python 3.11.9. Locks pin versions including transitive dependencies; they are not hash-verified supply-chain locks or guarantees for other OS/Python versions.

Start FastAPI from this root:

```powershell
.\starters\fastapi-lite\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir starters/fastapi-lite --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` or `http://127.0.0.1:8000/health`. Protected endpoints require a local user: follow [FastAPI setup](starters/fastapi-lite/README.md). Stop with Ctrl+C. A health response alone does not prove the full toolkit is verified.

Start mocks in another terminal: `python mocks/server.py` (port 4010). For Django use its [README](starters/django-crud/README.md).

## Contents

| Path | Purpose |
| --- | --- |
| AGENTS.md, .agents/skills/ | Portable instructions and four focused Codex workflows |
| starters/fastapi-lite/ | SQLAlchemy/SQLite, Pydantic, password-hashed Basic auth, owner-scoped CRUD and pytest |
| starters/django-crud/ | Django auth, SQLite, migrations, admin CRUD, object restrictions and tests |
| api/openapi.json | Exported and validated FastAPI contract |
| mocks/ | [Local mocks](mocks/README.md), fixtures, import contract and native Mockoon environment |
| bruno/ | Ten Bruno requests verified with the CLI against disposable FastAPI data |
| tools/ | Pinned Python quality tools, reviewed Bandit findings and native CLI lockfile |
| integrations/ | Optional hosted configuration and HTTPX adapter pattern |
| scripts/ | Reproducible setup, verification, bootstrap, contract export, SQLite backup |
| docs/ | Selection, security, frontend integration, persistence and execution report |

## Reuse for an approved project

```powershell
python scripts/new_project.py --starter fastapi-lite --destination ..\my-approved-project
```

Use `django-crud` instead for the separate Django option. Destination must not exist. Copying creates no environment, database, credentials, remote or Git commit. Follow the copied README, write project-specific AGENTS.md and approved contracts, then assign module owners.

Suggested four-person split: business logic; database/auth; Stitch frontend/mocks; tests/integration. Freeze contracts first, integrate early, preserve a working demo and use short reviewed branches. Six-hour readiness requires the actual frontend and a complete user journey; no frontend was supplied here.

Read [execution report](docs/SETUP_REPORT.md), [resource selection](docs/RESOURCE_SELECTION.md), [security limits](docs/SECURITY.md), [Stitch integration](docs/STITCH_INTEGRATION.md), and [backup/account switching](docs/PERSISTENCE.md).

The toolkit has its own Git repository. Review the original staged files, working tree edits and new untracked files separately. The original index alone omits Level 2. No commit or remote backup has been created.

## Level 2

After starter setup, run `python scripts/setup_level2.py --native`, then `python scripts/verify_level2.py`. Use trusted local inputs only. The native CLI dependencies have [open audit findings](docs/LEVEL2_DEPENDENCY_FINDINGS.json). See [Level 2 commands](docs/LEVEL2_USAGE.md) and the [completion report](docs/LEVEL2_COMPLETION_REPORT.md).
