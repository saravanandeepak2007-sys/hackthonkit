# Executed setup report — 2026-12-27

## A. Setup summary

Toolkit: `D:\MAIN_AGISNET\hackathon-backend-kit`.

Configured locally: independent Git repository on main; root AGENTS.md; four repository-local skills; portable non-secret Codex config; separate FastAPI and Django virtual environments; version-pinned dependency lockfiles; initialized SQLite schemas; FastAPI CRUD, hashed-password authentication and owner permissions; Django auth/admin, migrations, owner restrictions and CSRF tests; exported OpenAPI; synthetic mock server/scenarios; optional Bruno files; resource-selection and Stitch guides; optional hosted integration templates; HTTPX adapter; bootstrap and consistent SQLite backup helpers; automated verification.

Django's random local development secret was generated into its ignored .env. No secret was printed or staged. No default FastAPI user or Django superuser was created: choose your own credentials interactively before using protected APIs/admin. Health endpoints and all automated tests work without that manual provisioning.

Partial/optional: Mockoon OpenAPI import template and Bruno collection are prepared, but native application import/run was not tested. Documentation MCP is optional and disabled. Hosted integrations are templates only. No actual Stitch frontend was supplied or created.

Missing from PATH: uv, winget, choco, scoop, mockoon-cli and bru. These do not block local toolkit use. Desktop Mockoon/Bruno installation status was not established. Python launcher registration is missing; `python` works. Codex/npm PowerShell launchers are policy-blocked; their standard .cmd launchers work. Full inspection: [ENVIRONMENT.md](ENVIRONMENT.md).

## B. File inventory and versions

Important files:

- [Repository instructions](../AGENTS.md) and [quick start](../README.md).
- [.agents/skills](../.agents/skills): backend-resource-selector, python-backend-bootstrap, api-contract-validator and backend-quality-review, each with valid SKILL.md metadata.
- [FastAPI starter](../starters/fastapi-lite/README.md): app/{main,api,core,db,models,schemas,security,manage}.py, tests/test_api.py, requirements.in, requirements.lock, .env.example.
- [Django starter](../starters/django-crud/README.md): config/, records/, initial migration, tests, manage.py, requirements.in, requirements.lock, .env.example.
- [API contract](../api/openapi.json), [mock scenarios](../mocks/scenarios.json), [mock import template](../mocks/openapi.json), [Bruno collection](../bruno/bruno.json).
- [setup.py](../scripts/setup.py), [verify.py](../scripts/verify.py), [smoke.py](../scripts/smoke.py), [new_project.py](../scripts/new_project.py), [backup_sqlite.py](../scripts/backup_sqlite.py).
- [Resource decisions and official sources](RESOURCE_SELECTION.md), [frontend guide](STITCH_INTEGRATION.md), [security scope](SECURITY.md), [persistence/restore](PERSISTENCE.md).

Installed primary dependencies:

| Environment | Installed versions |
| --- | --- |
| FastAPI | FastAPI 0.168.5, Uvicorn 0.58.0, SQLAlchemy 2.0.59, Pydantic 2.14.4, pydantic-settings 2.16.4 |
| Security | pwdlib 0.4.2, argon2-cffi 25.1.0 |
| Testing/contracts | pytest 9.2.0, HTTPX 0.29.0, PyYAML 6.0.5, openapi-spec-validator 0.9.0 |
| Django | Django 5.2.20, python-dotenv 1.2.5, asgiref 3.14.0, sqlparse 0.6.1, tzdata 2026.6 |

All transitive pins are in the separate [FastAPI lock](../starters/fastapi-lite/requirements.lock) and [Django lock](../starters/django-crud/requirements.lock). Windows x64/Python 3.11.9 was tested. Other platforms/interpreters and fresh offline installations were not tested.

## C. Executed validation

Commands run included tool/version inspection; `git init -b main`; `python -m venv` for each starter; each environment's `python -m pip install -r requirements.in`; lockfile capture via `pip freeze`; `python scripts/setup.py` using the exact locks; contract export; four runs of the installed skill-creator quick_validate.py; database initialization; Django migrations; and `python scripts/verify.py`.

| Check | Actual result |
| --- | --- |
| Both dependency installations | Passed after approved package-network access |
| Setup rerun from exact lockfiles | Passed; both pip consistency checks passed |
| Skill-creator validator | Four skills valid |
| FastAPI pytest suite | 9 passed |
| Django test runner | 5 passed |
| Toolkit pytest suite | 7 passed |
| Django system check | No issues |
| Migration drift check | No changes detected |
| OpenAPI validation | FastAPI and mock import specifications valid; FastAPI export equals app schema |
| Mock behavior | Seven status scenarios plus health/create/delete/error behavior checked over loopback HTTP |
| Real FastAPI restart | Health, authenticated create/read and persistence across two distinct server processes passed |
| Real Django server | Temporary migrations, HTTP health and anonymous-access rejection passed |
| Bootstrap | Both starter copies exclude virtual environments, .env and databases; existing destinations rejected |
| SQLite backup/restore | Consistent backup, readable restored synthetic row, overwrite refusal passed |
| HTTP adapter | Synthetic success, invalid URL/payload, oversized payload and upstream HTTP failure checks passed |
| Git hygiene | Exclusions and candidate files checked; no matching credential indicators. Narrow scan, not exhaustive secret detection. |

21 automated test cases passed, plus process smoke tests, skill checks and dependency/migration checks. No known application test failures remain. Full command output is preserved locally in ignored `reports/verification.json`.

Encountered blockers and fixes: initial dependency/manual downloads were sandbox-blocked and succeeded with approval. Initial sandbox FastAPI TestClient execution stalled in Windows asyncio socketpair initialization; those runs were stopped and the suite passed outside the sandbox with approval. Git initially rejected ownership under the approved Windows user because the sandbox created the repository. The verifier now uses a command-scoped safe.directory value for this exact toolkit; no global trust setting changed. The resolved failure is retained in the verification report.

Known warning: Starlette 1.11.2 reports that HTTPX TestClient support is deprecated in favor of httpx2. The requested HTTPX tests pass with the pinned versions; review this compatibility before future dependency upgrades. No package vulnerability audit or production security certification was performed.

Not executed: real Codex account switching; GitHub creation/commit/push/backup; hosted integrations; Mockoon/Bruno native import/run; real Stitch integration; fresh-machine/offline reinstall; public deployment; load testing; full six-hour timed rehearsal. These are not claimed as passed.

## D. Persistence and Git state

Source, skills, instructions, manifests, mocks, contracts and scripts are on ordinary local storage, independent of a Codex session. Environments, the ignored Django secret and SQLite files remain on this laptop too; preserve them separately when needed. Processes must be relaunched after stopping. GitHub/provider authentication and Codex entitlements remain external dependencies if you choose to use those services.

Reusable files are staged in the toolkit's local repository for review. No commit, remote, push, deployment, billing change, global configuration change or account switch was performed. No existing parent application files were modified. Until the first approved commit and a separate backup, Git history does not protect these new files.

## E. Next actions

1. From toolkit root, run `python scripts/verify.py` whenever you need to recheck it. Codex sandbox execution may require loopback/socket approval on this Windows setup.
2. For FastAPI, enter starters/fastapi-lite and run `.\.venv\Scripts\python.exe -m app.manage create-user --username demo`; choose your password interactively. Start Uvicorn using README.md and use `/docs`.
3. For Django, its .env and schema are already initialized on this laptop. Enter starters/django-crud, run `.\.venv\Scripts\python.exe manage.py createsuperuser`, then the README runserver command. On a restored copy, generate configuration/migrate first.
4. For mock frontend work, run `python mocks/server.py` from toolkit root. Native desktop apps are optional.
5. After a real architecture is approved, use new_project.py with a new destination and follow its copied README/AGENTS.md. No real project was started here.
6. Review staged files and authorize a first commit/backup when ready. GitHub operations, system-wide installs and any deployment need separate authorization. Perform the documented account-switch test manually only when ready; it has not been performed.
