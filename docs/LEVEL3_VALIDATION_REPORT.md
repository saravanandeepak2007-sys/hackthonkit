# Level 3 validation report

28 December 2026 · Windows 11 Pro x64 · Python 3.11.9 · Node 24.19.0 · npm 12.0.2

**CONDITIONALLY COMPLETE** — Local resource selection, adapter templates and approval gates passed. Installation with a real wheelhouse, optional service connections, hardware workloads, hosted execution and real frontend integration remain unverified. No real hackathon project was built. Additional spending was ₹0.

## Scope and preservation

The initial working tree was clean on main at `e934beb5d49bbe3b32c2eea535c38128eaea5aa5`, with an existing origin. No remote operation, commit, staging, account change, billing configuration, dependency install or deployment was performed. Local PowerShell execution required permission outside the failed sandbox startup and a process-only trust exception for this repository. No global Git or execution-policy change was made.

- Extended only the existing [selector skill](../.agents/skills/backend-resource-selector/SKILL.md) among tracked files. The other three skills, AGENTS.md, starter sources and locks, OpenAPI, mocks, Bruno collection, quality rules, workflow and previous documents were preserved. The two existing demo database files and local Django settings retained their previous hashes. Normal checks regenerate ignored reports.
- Added [20-resource catalog](../resources/level3/catalog.json), catalog and brief schemas, configuration and state examples, a state contract, four synthetic cases, a wheel hash inventory, [Python modules](../integrations/level3/), [PowerShell activation](../scripts/activate_level3.ps1), two acceptance suites and four Level 3 guides. These files are local Git candidates pending separate authorization. The catalog has a version field and a checked schema.
- No new tools were needed. Existing HTTPX, jsonschema, pytest, SQLite, Ruff and Bandit sufficed. The FastAPI environment exposed `fastapi.sse`. No optional Python modules for Psycopg, Redis, Paho, websockets, wsproto, pxr, Ollama, Supabase, PocketBase or Appwrite were detected there. No psql, redis-server, mosquitto, ollama, pocketbase, usdcat or docker executable was found on PATH. This does not rule out installations elsewhere.

## Reproducible outcomes

Commands were run from the toolkit root. Use the FastAPI environment for pytest and selector commands. The baseline preceded source changes. The final run exercised all existing checks plus the new tests discovered by the toolkit suite.

| Command or inspection | Result |
| --- | --- |
| Baseline `python scripts/verify_level2.py` | Exit 0 at 06:12:50 UTC. 9 FastAPI, 5 Django, 17 toolkit tests passed, as did quality, smoke and native checks. |
| `-m pytest -q tests/test_level3_adapters.py --tb=short` | 26 passed independently, including all nine profiles and invalid, unauthorized, stale, oversized and timeout paths where applicable. |
| `-m pytest -q tests/test_level3_selection.py tests/test_level3_adapters.py --tb=short` | 58 passed on the initial combined run. After additional hardware, service quota and parser checks, 60 passed in 2.59 s. 34 selection, schema, activation and lock cases plus 26 adapter cases. |
| `-m integrations.level3.selector` on all four cases | All exited 0. Each returned two or more alternatives within the synthetic timebox, per-resource reasons and local fallbacks, risks, exclusions and mandatory architecture approval. A short timebox, invalid dimensions, missing prerequisites or unaffordable requirements were rejected or blocked in tests. |
| `scripts/activate_level3.ps1` | Preview for MQTT and Redis passed. A temporary MQTT-only export produced just its one wheel pin and supporting event code. Missing export approval, installation without prerequisites and overwrite attempts each failed as expected. The test exported no real project, installed nothing and discarded its temporary directory. Python export tests covered all nine profiles. |
| `-m pip check` in all three existing environments and `npm.cmd ls --all --offline --ignore-scripts --json` | Exit 0 throughout. 642 installed npm entries in the local metadata. Lock consistency checks are separate from vulnerability scanning. |
| Public [PyPI JSON metadata](https://docs.pypi.org/api/json/) for the 14 exact wheel pins | Matched filenames and SHA-256 metadata for non-yanked wheels. Checked applicable package requirements against pins on Python 3.11.9 Windows x64. No wheel bytes downloaded or executed. This does not validate import, ABI or driver behavior. |
| Final `python scripts/verify_level2.py` | Exit 0 at 06:24:55 UTC. 9 FastAPI, 5 Django and 77 toolkit tests passed, 91 Python total. Mockoon CLI 9.12.0 passed import, validation, six operations, seven item scenarios and health failure. Bruno CLI 4.4.0 passed all 10 requests and tests against local FastAPI. |
| Ruff and Bandit via `python scripts/quality.py` | Ruff lint and format checks exited 0. Bandit raw exit 1, reviewed gate 0. Same 27 reviewed low findings as baseline, zero unreviewed findings or errors. No review exceptions added. Bandit scans Python integration code. PowerShell was checked separately. |
| Database and contract checks | Django system check and migration drift checks passed. FastAPI HTTP stop/restart, disposable Django migrations, SQLite backup/restore, OpenAPI comparisons, simulated frontend boundary and CORS tests passed. Both pytest runs emitted the known HTTPX TestClient deprecation warning. |
| Git and secret checks | 127 source candidates were scanned during verification before this report. The final hygiene check included all 128. No matching secrets, ignored indexed files or whitespace errors were detected. Additional local checks covered paths, links, case collisions, private settings and output exclusions. Pattern scanning cannot prove the absence of secrets. Git warned about LF to CRLF conversion. |

The full verification command invokes the quality, starter/toolkit and native phases. The latest evidence is in ignored `reports/level2.json`, `quality.json`, `verification.json`, `native.json`, `bandit.json` and `bruno.txt`. Subsequent runs replace those files.

## Selection exercises

These outputs use fictional workloads and hypothetical readiness flags. **All times are estimates in elapsed minutes**, separate from measured test runtime. The four-way delivery plan and estimate formula are in the [selection policy](LEVEL3_SELECTION_POLICY.md).

| Case | Preferred combination | Alternative and trade-off | Risk and fallback |
| --- | --- | --- | --- |
| AI web | FastAPI, demo identity, SQLite, local Ollama · 210 | Django sessions, SQLite, same model · 225. Adds admin capabilities without a current need. | Verify model rights, speed and working memory. Use a smaller proven model or disclose fixture replay. |
| CRUD management | Django admin, sessions, SQLite, polling · 210 | Same foundation with SSE · 275. Adds an async deployment and persistent streams. | Verify CSRF and ownership. Manual refresh is a possible scope reduction. |
| IoT monitoring | FastAPI, demo identity, SQLite, MQTT, local Mosquitto, validated events and polling · 235 | Django sessions with the same ingestion and polling · 250. FastAPI with SSE also fits at 265. | The device protocol is mandatory only here. Check topic ACLs, QoS duplicates and availability. Replay fixtures for rehearsal. |
| Digital twin | FastAPI, demo identity, SQLite, state contract, OpenUSD mapping and SSE · 250 | Same with WebSockets · 270. Duplex complexity is unnecessary for the specified one-way push. | Verify stage, asset permissions, binding and memory. JSON replay omits USD rendering. |

All four avoid paid dependencies, Redis, microservices and unnecessary PostgreSQL. Where a single-channel duplex requirement leaves only one supported starter, the tool requests another evaluated option. It cannot approve a project.

## Remaining checks

1. Review live [provider quotas and licensing](LEVEL3_RESOURCE_CATALOG.md) again before any use. Appwrite Free numerical limits remain unverified. The [last Level 2 audit](LEVEL2_FINAL_STATUS.md#npm-security-review) recorded 14 high and 6 moderate npm development dependency entries. No new online audit was run. Use only trusted synthetic native inputs. No Python advisory clearance is claimed.
2. Obtain separate authorization for any real export or installation. Validate selected wheels in a new environment and test the actual API, TLS, ownership, authorization and outage behavior. No live PostgreSQL, Redis, MQTT broker, managed identity, Supabase RLS, Appwrite, PocketBase, native OpenUSD, model inference, SSE or Python WebSocket service was exercised. The [adapter cookbook](LEVEL3_USAGE.md#adapter-cookbook) lists timeout and trust boundaries.
3. Confirm portability on the intended machine. Source, examples and tests have no dependency on a Codex identity. Fresh install, account switching, service entitlements and GitHub-hosted CI are separate checks. Follow the [account procedure](PERSISTENCE.md#manual-account-switch-test-not-performed) after preserving the new files. The earlier backup and commit predate Level 3.
4. Confirm the real Stitch export, browser login, error rendering, refresh, sign-out and two-user isolation in an approved project. Rehearse the six-hour target with the actual team. No production readiness or delivery deadline is certified.
