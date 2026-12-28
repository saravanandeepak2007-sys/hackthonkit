# Level 2 backend acceleration and validation

**CONDITIONALLY COMPLETE**. The local workflow passed all three phases. The online npm audit remains open. Hosted CI, a real Stitch frontend and a manual account switch still need verification.

Local Windows review on 2026-12-28. The existing 67-path toolkit was located at `D:\hackathon-backend-kit`. The earlier nested path under MAIN_AGISNET was absent. All changes were confined to the standalone toolkit. The AgisNet application, business logic, Basic authentication requirements and exported FastAPI contract were left intact.

## A. Installed tools

Paths below are relative to the toolkit unless a drive is shown. Interpreter and package versions describe this run.

| Tool | Version | Location | Use |
| --- | --- | --- | --- |
| Python | 3.11.9 | `C:\Users\USER\AppData\Local\Programs\Python\Python311\python.exe` | Setup and orchestration |
| Git | 2.55.0.windows.5 | `C:\Program Files\Git\cmd\git.exe` | Status, exclusions and source review |
| Node.js | 24.19.0 | `E:\tech\node.exe` | Run native API clients |
| npm | 12.0.2 | `E:\tech\npm.cmd` | Install, lock and audit development packages |
| FastAPI, SQLAlchemy, Pydantic | 0.168.5, 2.0.59, 2.14.4 | `starters/fastapi-lite/.venv` | Existing HTTP API, SQLite and validation |
| pytest, HTTPX, openapi-spec-validator | 9.2.0, 0.29.0, 0.9.0 | Same FastAPI environment | Test execution, loopback HTTP and contract validation |
| Django | 5.2.20 | `starters/django-crud/.venv` | Existing ORM, auth, admin and test runner |
| Ruff | 0.17.8 | `tools/quality/.venv` | Check imports, errors, common mistakes and formatting |
| Bandit | 1.9.4 | `tools/quality/.venv` | Static Python security scan |
| Mockoon CLI | 9.12.0 | `tools/node/node_modules/@mockoon/cli` | Import, validate and serve synthetic data |
| Bruno CLI | 4.4.0 | `tools/node/node_modules/@usebruno/cli` | Run the API collection against real FastAPI |

The Python starters, Git and Node tooling already existed. The four Level 2 tools were provisioned locally with separate pinned development dependencies. No system install, paid service, cloud setup or desktop application was required.

## B. Configured resources

| Area | Changes |
| --- | --- |
| Quality | Added `pyproject.toml`, `tools/quality/requirements.in`, `requirements.lock`, `bandit-reviewed.json` and `scripts/quality.py`. Reviewed imports and formatting across both starters, scripts, tests, mocks and the HTTP adapter. Fixed the loop variable capture in `tests/test_utilities.py`. |
| Verification | Updated `scripts/verify.py` and `scripts/smoke.py` with explicit failure checks. Added `scripts/setup_level2.py`, `scripts/verify_level2.py`, `scripts/run_native.py`, `scripts/native_tools.py` and `scripts/native_env.py`. Added `tools/node/package.json` and its lockfile. |
| Contracts and mocks | Extended `scripts/export_contract.py`, added `scripts/build_mock_contract.py` and `scripts/build_mockoon.py`. Replaced the partial mock import template with all six operations from `api/openapi.json`. Added `mocks/mockoon.json` with explicit query rules. Fixed the 503 example and restricted the fallback mock to documented verbs so invalid calls cannot appear successful. |
| Collection | Added `bruno/environments/ci.bru`. The create request captures the returned ID for get, update and delete. Added 401, 403, 404 and 422 cases. Runtime account variables replace any need for stored passwords. |
| Tests and CI | Expanded `tests/test_toolkit.py`. Added `tests/test_frontend_contract.py`, `tests/test_level2_contracts.py` and [backend-quality.yml](../.github/workflows/backend-quality.yml). No frontend was generated. |
| Guides and evidence | Updated [README](../README.md), [AGENTS](../AGENTS.md), [mocks](../mocks/README.md), [Stitch](STITCH_INTEGRATION.md) and [persistence](PERSISTENCE.md). Added [commands](LEVEL2_USAGE.md), [dependency findings](LEVEL2_DEPENDENCY_FINDINGS.json) and this report. |

The workflow filters pushes and pull requests, allows manual dispatch and uses Python 3.11 and Node 24 on a standard Ubuntu runner. It grants only `contents: read`, disables persisted checkout credentials and runs setup, quality, both starter suites, contracts and native tools. It has no deployment step or repository secrets. The commit pins correspond to [checkout v7.0.1](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1), [setup-python v7.1.0](https://github.com/actions/setup-python/commit/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0) and [setup-node v7.2.0](https://github.com/actions/setup-node/commit/8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce).

## C. Verification results

Run from the toolkit root. Ignored `reports/` holds local machine evidence and is refreshed on rerun. The reproducible commands and this summary live with the source. In the tables, commands prefixed by `-m` use the relevant virtual environment's Python.

### Baseline, setup and review history

| Check and command | Exit | Result and evidence |
| --- | --- | --- |
| Pre-change `python scripts/verify.py` | 0 | Independently reproduced the 21-test baseline on this computer. FastAPI 9, Django 5, toolkit 7. The latest run replaces the baseline JSON. |
| `python scripts/setup.py` and `python scripts/setup_level2.py` | 0 each | Reused the two starter environments and the quality environment. All three `-m pip check` commands succeeded. A clean Python install on a second OS remains untested. |
| Initial check-only `-m ruff check .` and `-m ruff format --check .` | 1 each | 26 import ordering issues, four unused imports, one late import and one loop variable capture. 28 files needed formatting. See `ruff-initial.json` and `ruff-format-initial.txt`. |
| Reviewed Ruff changes | 0 | Applied scoped `--select I,F401 --fix` for imports and `ruff format`. Resolved the late import and closure manually. Reviewed and formatted newly added scripts separately. |
| Initial `-m bandit -r` scan of toolkit source | 1 | 18 low findings in `bandit-initial.json`. Replaced six script assertions with explicit runtime checks. See section E. |
| `npm.cmd audit --json` in `tools/node`, before and after compatible fixes | 1 each | 27 affected packages initially and 22 after remediation. See `npm-audit-before.json` and `npm-audit.json`. This registry-backed review is separate from the local quality gate. |
| `npm.cmd audit fix --dry-run --ignore-scripts` followed by compatible `npm.cmd audit fix --ignore-scripts` | 1 each | Previewed changes, updated two transitive versions and removed 30 packages. Findings remain. See `npm-fix-preview.json` and `npm-compatible-fix.txt`. No forced downgrade. |
| `npm.cmd ci --ignore-scripts --no-fund --offline --cache ../../reports/npm-cache` in `tools/node` | 0 | Reinstalled 644 packages using the lockfile and previously populated local cache. See `npm-ci-offline.txt`. Offline audit output cannot clear online findings. |
| `python scripts/build_mock_contract.py` and `python scripts/build_mockoon.py` | 0 each | Rebuilt the mock-only OpenAPI 3.0.3 document and native fixture from the existing FastAPI 3.1.0 contract. Native import disables external references. |
| Intermediate `python scripts/run_native.py` | 1, then 0 | Windows console decoding failed while reading Bruno output. Explicit UTF-8 decoding fixed it. The harness now requires ten named results and ten passing tests, and saves only verified names and codes. |
| Intermediate `python scripts/quality.py` | 1, then 0 | Three new or changed subprocess findings blocked the run. Reviewed the importer and CLI wrapper, then recorded their contexts and reasons. |
| Root `python scripts/setup_level2.py --native` with process-local `npm_config_offline=true` | 0 | The quality lock and npm lock installed via the documented script. The npm cache already contained the required packages. See `setup-level2-offline.txt` for package deprecation warnings. |

### Final verification

`python scripts/verify_level2.py` **exited 0** on 2026-12-28 at 05:17:43 UTC. All three child commands exited 0 in `reports/level2.json`. The final **31 Python tests** include all 21 baseline cases, seven new frontend contract cases and three new cross-tool or workflow tests. The ten Bruno tests are separate.

| Test and command or method | Exit | Observed result and evidence |
| --- | --- | --- |
| `python scripts/quality.py` | 0 | Ruff and the reviewed Bandit gate passed. `quality.json` lists exact scanner arguments and distinct exit codes. |
| `-m ruff check .` and `-m ruff format --check .` | 0 each | No lint errors or required formatting changes. See `ruff.txt` and `format.txt`. |
| `-m bandit -r` with source targets, `-c pyproject.toml -f json` | 1 raw, 0 reviewed | 35 files, 27 low findings reviewed, zero unknowns and zero scan errors. See `bandit.json` and section E. |
| `python scripts/verify.py` | 0 | Eight command checks passed, plus Git hygiene. `verification.json` contains commands, working directories and test output. |
| FastAPI `-m pytest -q` | 0 | 9 passed. Includes CRUD, validation, user isolation, permissions, persistence, CORS and safe errors. One dependency warning. |
| Django `manage.py check`, `manage.py makemigrations --check --dry-run`, `manage.py test --verbosity 1` | 0 each | No system issues or model drift. 5 tests passed for health, access, ownership, admin CRUD and CSRF using a test database. |
| Toolkit `-m pytest tests -q` | 0 | 17 passed, including the fallback mock, clean starter copies, adapter cases and SQLite backup/restore. One dependency warning. The next three rows are included in these 17. |
| Frontend contract client in `tests/test_frontend_contract.py` | 0 in suite | Configured loopback base URL, CRUD schemas and empty 204, malformed JSON and invalid title 422, anonymous and wrong-password 401, reader 403 and allowed/denied preflight. In-process client only. |
| OpenAPI and cross-tool checks in `tests/test_toolkit.py` and `tests/test_level2_contracts.py` | 0 in suite | Both OpenAPI documents validated. The real export matched the running application's schema. All six operations matched the mock and collection. Checked 37 saved mock responses, Bruno request schemas, credential placeholders and the deliberate invalid case. |
| Workflow YAML in `test_workflow_structure_and_pins` | 0 in suite | PyYAML parsing, event types, read-only permissions, timeout, action SHA format, disabled checkout credentials and required commands passed. Local structure checks only. |
| FastAPI interpreter running `scripts/smoke.py` | 0 | Created an item over HTTP and read it after stopping and restarting FastAPI with the same temporary SQLite file. Django migrated a disposable database, returned healthy and rejected anonymous access with 401. |
| `python scripts/run_native.py` with Mockoon | 0 | Native OpenAPI import, route comparison and validation passed. Exercised GET, POST, PUT and DELETE over loopback. Verified 200, 201, 204, 401, 403, 404, 422, 429, 500 and 503, including the challenge and retry headers. See `native.json`. Failures are simulations. |
| Same command with Bruno `run --env ci` and temporary base URL | 0 | 10 requests and 10 tests passed against FastAPI. Health, list, create, get, update, unauthorized, invalid, forbidden, missing and delete returned 200, 200, 201, 200, 200, 401, 422, 403, 404 and 204. Confirmed the list was empty after cleanup. See `native.json` and `bruno.txt`. |
| Git hygiene in `scripts/verify.py`, `git diff --check`, `git diff --cached --check` | 0 each | 96 candidate paths checked, 67 staged. Exclusion probes passed for local settings, databases, environments, npm packages and reports. No selected secret or whitespace indicators. No hardcoded Windows paths found in 62 scripts, lockfiles and configuration files checked separately. |

## D. Remaining blockers

- **Dependency risk.** The online npm audit remains open. See section E before using the native clients with other projects.
- **Stitch.** No frontend export was available in the toolkit. The contract client exercises FastAPI without a browser. Real frontend configuration, session management, rendering, refresh, sign-out and end-to-end isolation need an export and browser tests.
- **GitHub.** Hosted Linux execution is pending. YAML and local commands cannot verify GitHub dispatch, platform-specific package installation or runner behavior. There was no remote, commit, push, hosted run, deployment or billing change.
- **Account transfer.** No sign-out, account switch, cross-machine restore or cloud reauthorization was attempted. The CLI checks do not exercise the optional desktop interfaces.
- **Maintenance.** FastAPI's test client emits a Starlette deprecation warning about HTTPX. Verify the suggested replacement with the locked stack before changing dependencies. Other OS and runtime combinations were not tested.

## E. Security findings

**Confirmed package advisory matches.** The online npm audit fell from 27 affected package entries to 22 after compatible remediation. The remaining entries are 15 high and 7 moderate with zero critical. These include dependents, so the count can exceed the number of distinct advisories. The [filtered audit](LEVEL2_DEPENDENCY_FINDINGS.json) records package names, affected locked versions, advisory links, ranges and npm's suggested changes. The findings concern development CLI dependencies. Reachability in the tested local workflow was not established.

Examples include [Faker's template advisory](https://github.com/advisories/GHSA-qxc2-j82w-r537) affecting the locked 9.9.0 and [the ws memory exhaustion advisory](https://github.com/advisories/GHSA-37g9-w4hg-h9qr) affecting 8.21.3. Prefer compatible CLI releases containing patched dependencies. Rerun the online audit, review the lockfile and repeat native tests before adopting upgrades. Further automatic remediation proposed major downgrades to Mockoon 1.5.0 and Bruno 3.2.0. No forced change was made.

**Risk controls.** Use trusted collections and synthetic data only. The native harness restricts inherited environment variables, uses temporary loopback services, disables remote OpenAPI references, Mockoon proxying and template rendering, and saves only verified Bruno status data. npm lifecycle scripts are disabled during installation. These measures do not isolate an untrusted executable from the operating system.

**Python findings.** Replaced six B101 assertions in verification scripts because optimized Python can remove assertions. All final findings were low severity in command-line scripts. There were no medium or high Python findings, skipped tests or scan errors in the selected source.

| Rule | Count | Review and follow-up |
| --- | --- | --- |
| B404 | 9 | Import-only alerts. The imports themselves represent no executed command. Reviewed the associated call sites separately. |
| B603 | 18 | Potential command-execution risk. Reviewed fixed argument lists, executable resolution and call sites. No shell mode or HTTP-supplied command arguments were found. Require a trusted checkout, PATH, interpreters and package manifests. Recheck if inputs change. |

The [per-finding review](../tools/quality/bandit-reviewed.json) records the source context and rationale. New, changed, extra or higher-severity findings fail the gate. The scan covers FastAPI application code, Django management, configuration and records, integrations, scripts and mocks. Tests, generated migrations, caches and environments are excluded. Static scanning and selected Git secret patterns cannot prove absence of vulnerabilities or leaked secrets. Basic auth remains a local demonstration. Never embed accounts, passwords or private service keys in a frontend.

## F. Account independence

The four local skills, AGENTS.md, project configuration, scripts, locks, contracts, workflow, mocks, Bruno collection and guides live on disk under the toolkit root. No local verification step uses Codex credentials, chat history or an authenticated GitHub connection. The optional documentation MCP is commented out. GitHub access and any connected cloud tools have separate authentication and may require reauthorization.

The original 67 paths remain staged on `main`. Level 2 includes 35 working-tree edits and 29 untracked files. A backup must include the complete current source tree. The index alone omits Level 2. There is no commit or remote backup. Environments, databases, private configuration, caches and run reports are ignored. Rebuild environments from the locks on another machine. Use the [manual account-switch procedure](PERSISTENCE.md#manual-account-switch-test-not-performed) to compare results before and after changing accounts.

## G. Final readiness verdict

**CONDITIONALLY COMPLETE** for local hackathon development using trusted synthetic inputs. The existing starters, quality gate, contract checks, native API tools and SQLite persistence all passed locally. Review the remaining dependency risks before wider use. Keep hosted CI, browser integration and account-switch validation pending until each has direct evidence. This review provides no production security certification.

To repeat the full local run from this folder's parent, use the [setup guide](LEVEL2_USAGE.md) if needed and run `python scripts/verify_level2.py`.
