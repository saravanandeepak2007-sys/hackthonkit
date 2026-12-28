# Level 2 final status

28 December 2026 · Windows x64 · D:\hackathon-backend-kit · ₹0 additional spending

**Verdict — Ready for local development with trusted synthetic inputs** The full Level 2 script passed, with 31 Python and 10 Bruno tests passing. The online npm audit still fails with 14 high and 6 moderate development dependency entries. Hosted CI, an account switch, real Stitch integration and comparison with the missing older copy remain unverified. Production readiness is outside this verdict.

## Preservation and scope

- Read the [prior report](LEVEL2_COMPLETION_REPORT.md). On entry, `main` had no commits or remotes. All 67 index entries were staged additions, 35 of those had further edits and 29 files were untracked. The 96 working files included the untracked Level 2 resources. The index alone would omit them.
- Before editing, created `%LOCALAPPDATA%\HackathonBackendKitBackups\pre-final-20261228-105538.zip` with exclusive creation. Verified ZIP integrity and compared every extracted byte in memory with its input. SHA-256 is `d7230209b1fb073e2c68857c094e909e3127f6145af29f31bb29622b4ff2553e`. It contains separate `source/` (96), `staged/` (67), index modes, nine previous reports and a SHA-256 manifest. It excludes private settings, databases, environments, caches and Git internals. Restore only into a new empty location. This is a same-machine source backup.
- The old path in [SETUP_REPORT.md](SETUP_REPORT.md), `D:\MAIN_AGISNET\hackathon-backend-kit`, was absent. Searches by toolkit name and distinctive files in accessible D:, E: and user-profile folders found only the current tree. System and dependency folders were excluded and 13 profile paths were inaccessible. **Older-copy differences remain unknown.** If recovered, inventory its Git state separately and compare source paths and hashes read-only before deciding what to keep. Neither tree was replaced or merged.
- Changes in this pass cover `tools/node/package.json` and `tools/node/package-lock.json`, `.gitignore`, `scripts/verify.py` exclusion probes, [usage guidance](LEVEL2_USAGE.md) and this report. Generated evidence and installed dependencies stay ignored. No starter code, application architecture, API contract, collection, mock, CI workflow or account was changed.

## npm security review

**Online registry audit in `tools/node`** · Node 24.19.0 · npm 12.0.2

| Command or check | Outcome |
| --- | --- |
| Initial `npm.cmd audit --json` | Exit 1. Reproduced the [previous findings](LEVEL2_DEPENDENCY_FINDINGS.json) exactly, with 15 high, 7 moderate and 0 critical package entries. |
| `npm.cmd audit fix --package-lock-only --ignore-scripts` on a disposable copy | Exit 1. No lock changes. Registry version lists showed no newer CLI release. No forced fixes or major downgrades. |
| Candidate `npm.cmd install --package-lock-only --ignore-scripts --no-audit` and `npm.cmd ci --ignore-scripts --no-audit` | Passed. Two preliminary resolutions retained nested ws. Resolving that stale entry afresh in the trial lock removed it. Clean install of 642 packages passed Mockoon and Bruno. A Windows encoding error printing the dependency tree was resolved by reading the saved UTF-8 output. |
| In-place `npm.cmd install --offline --ignore-scripts --no-fund --no-audit --cache ../../reports/npm-cache` | Exit 0. Updated Axios and removed the obsolete nested ws and unused proxy-from-env. `npm.cmd ls axios ws --all` passed. Installed lock metadata matched all 642 locked versions and integrity fields. |
| Final `npm.cmd audit --json` | **Exit 1. 14 high, 6 moderate, 0 critical, 0 low.** 20 affected package entries, including dependents, across 15 distinct advisory URLs. |
| `npm.cmd audit --omit=dev --json` | Exit 0 before and after. Both CLIs are dev dependencies. This manifest has no production dependencies. This check says nothing about Python package vulnerabilities. |

The two [npm overrides](https://docs.npmjs.com/cli/v11/configuring-npm/package-json/#overrides) replace exact upstream pins within the same major versions. Compatibility was tested for these workflows. Revisit the overrides at every Bruno upgrade and remove them once upstream supplies fixed versions.

- **Moderate resolved** — Bruno CLI 4.4.0, its JS package and requests package used [Axios 1.21.0](https://github.com/advisories/GHSA-26pv-57r2-4g6r). The override targets 1.21.0 and resolves to 1.22.0. Bruno uses Axios for HTTP. The collection uses an absolute loopback base URL, outside the advisory's slash-only base URL case.
- **High resolved** — Bruno CLI → `@usebruno/requests@0.23.0` → [ws 8.21.3](https://github.com/advisories/GHSA-37g9-w4hg-h9qr) now shares Mockoon's 8.23.4. The override is scoped to that requests version. The HTTP collection does not open WebSockets. A separate synthetic loopback open, echo and close through Bruno's `WsClient` passed on the original, clean trial and final trees.

### Remaining exposure

These packages run on the developer machine or CI runner when invoking the Node tools. Neither Python starter imports them. The paths below group all 20 entries. H and M refer to npm's package severity. The [baseline advisory list](LEVEL2_DEPENDENCY_FINDINGS.json) retains the individual ranges and links, including the two now-resolved entries. Current local evidence is in `reports/final-105538/{audit,final-audit,final-prod}.json`.

| Affected dependency paths | Runtime boundary and reason still open |
| --- | --- |
| `@mockoon/cli` 9.12.0 H → `@mockoon/commons-server` 9.12.0 H → `@faker-js/faker` 9.9.0 H. Also `@usebruno/cli` 4.4.0 H → `@usebruno/requests` 0.23.0 H → Faker | [Faker template processing](https://github.com/advisories/GHSA-qxc2-j82w-r537) can execute code with unsafe input. Mockoon responses disable templating. The collection uses synthetic values. Fixed Faker 10.5.0 crosses the pinned major. |
| Mockoon → `@oclif/core` 4.14.0 M → `minimatch` 10.2.6 M. Also via `@oclif/plugin-help` 6.3.0 M → core | Complex patterns can exhaust resources or match unintended paths. The harness passes fixed commands and local filenames. Both advisory ranges extend beyond the permitted 10.x line. |
| Bruno → `csv-parse` 5.6.0 M | Column parsing can replace prototypes. No CSV data file is supplied. Fix requires 7.0.2 or newer. |
| Bruno → `@usebruno/js` 0.56.0 H → `uuid` 10.0.0 M. JS also depends on requests | The affected UUID APIs use caller-provided buffers. No such call in the collection. Fix requires 11.1.1 or newer. |
| Bruno → JS → `cheerio` 1.2.0 H → `cheerio-select` 2.1.0 H → `css-select` 5.2.2 H → `css-what` 6.2.2 M or `domutils` 3.2.2 H. Cheerio and cheerio-select also use domutils directly | Untrusted selectors and nested documents risk selector injection, excess CPU, memory use or stack exhaustion. Requests and tests use JSON without HTML selectors. Fixed versions are outside the declared major ranges. |
| Cheerio → `htmlparser2` 10.1.0 H → domutils. Cheerio → `parse5` 7.3.0 H directly and via `parse5-htmlparser2-tree-adapter` 7.1.0 H or `parse5-parser-stream` 7.1.2 H | Malformed HTML can exhaust parser resources. No HTML parsing is requested in this collection. The parse5 fix requires 8.1.1 or newer. |

Remaining npm suggestions downgrade Mockoon to 1.5.0 or Bruno to 1.19.0. Defer until compatible releases are available. Re-audit, review the lock diff, repeat a clean install and rerun the complete suite. Installation also warned about deprecated uuid, crypto-js, whatwg-encoding and node-domexception.

**Use only trusted synthetic inputs.** Keep loopback binding, external reference resolution off, Mockoon proxy and admin API off, runtime-only disposable passwords, restricted child environments and npm installs with lifecycle scripts disabled. These controls reduce exposure. They do not sandbox Node or prove advisory paths unreachable. For untrusted inputs skip the native clients and use `python scripts/quality.py` and `python scripts/verify.py` on trusted source only.

## Local verification

`python scripts/verify_level2.py` exited **0** at 05:34:18 UTC. The three child processes `python scripts/quality.py`, `python scripts/verify.py` and `python scripts/run_native.py` each exited 0. Python 3.11.9 ran **31 passing tests** with no skips. Bruno's ten tests are separate. The online npm audit above is independent.

| Area | Command or evidence | Actual result |
| --- | --- | --- |
| Python locks | `-m pip check` and installed version comparisons in each environment | All passed. 45 FastAPI, 5 Django and 9 quality pins matched. Dependency consistency only. |
| Ruff 0.17.8 | `-m ruff check .` and `-m ruff format --check .` | Both exit 0. 61 files already formatted. |
| Bandit 1.9.4 | Recursive scan with `pyproject.toml`, exact arguments in `reports/quality.json` | Raw exit 1. Reviewed gate exit 0. 35 files, 9 B404 imports and 18 B603 subprocess calls, all low and matched to [reviews](../tools/quality/bandit-reviewed.json). No medium, high, unknowns or errors. Trust the checkout, executable paths and tools. Tests and generated migrations are excluded. |
| FastAPI 0.168.5 | Starter `-m pytest -q` | 9 passed including CRUD, validation, credentials, ownership, restart, CORS and safe errors. |
| Django 5.2.20 | `manage.py check`, `manage.py makemigrations --check --dry-run`, `manage.py test --verbosity 1` | No system issues or migration drift. 5 passed including permissions, ownership, admin CRUD and CSRF. |
| Toolkit | FastAPI interpreter `-m pytest tests -q` | 17 passed including seven frontend contract cases, both OpenAPI documents, six matching operations, 37 mock responses, workflow checks, bootstrap, fallback mock, HTTP adapter and SQLite backup/restore. |
| Persistence | FastAPI interpreter `scripts/smoke.py` | HTTP create and read across a real stop and restart with the same temporary SQLite file. Django disposable migrations, health and anonymous 401 passed. Both original demo databases and Django’s local environment file retained identical SHA-256 hashes. |
| Mockoon CLI 9.12.0 | Native import, route comparison, validation and loopback HTTP | Six operations, seven item scenarios and health failure passed. Observed 200, 201, 204, 401, 403, 404, 422, 429, 500 and 503. Failures are synthetic. |
| Bruno CLI 4.4.0 | `run --env ci` with disposable FastAPI URL | 10 requests, 10 passing tests. Health, list, create, get, update, unauthorized, invalid, forbidden, missing, delete returned 200, 200, 201, 200, 200, 401, 422, 403, 404, 204. Cleanup left an empty list. |

Each pytest suite emitted a Starlette TestClient deprecation warning about HTTPX. Evaluate a replacement separately against the locked stack. Machine evidence is in ignored `reports/level2.json`, `quality.json`, `bandit.json`, `verification.json`, `native.json` and `bruno.txt`. Desktop clients were outside this CLI run.

## Portability and remaining manual steps

### Account switch

The local files include [AGENTS.md](../AGENTS.md), the four skills under `.agents/skills/` (api-contract-validator, backend-quality-review, backend-resource-selector and python-backend-bootstrap), commented optional MCP configuration, starter sources, locks, CI, contracts, mock fixtures, Bruno collection and operating guides. The metadata test checks names, descriptions and instructions. Local checks use disk resources and installed runtimes. No hardcoded local toolkit paths were found in executable source or configuration.

1. Keep the verified backup. Save the current `reports/{level2,quality,verification,native}.json` and `bruno.txt` in a new private folder before rerunning. The scripts replace reports.
2. When authorized, manually change Codex accounts in the supported interface. Reopen the same folder under the same OS user. Confirm project trust, read AGENTS.md and check all four skills and both starter commands.
3. Run `python scripts/verify_level2.py` and compare phase exits, counts, warnings, SQLite checks and HTTP statuses. Keep separate evidence and reauthorize optional integrations only if needed. See the [switch procedure](PERSISTENCE.md#manual-account-switch-test-not-performed).

**Pending** — real account switch, cloud entitlements, another machine and fresh Linux installation. Do not transfer credentials or copy venvs. Restore source and recreate environments with [setup instructions](LEVEL2_USAGE.md). A clean machine needs compatible Python, Node, npm, Git and registries or an adequate package cache. No fully offline cross-machine recovery was demonstrated.

### Git and backup

Git 2.55.0 reported different Windows owners for this folder and the running user. Read-only checks used a process-scoped trust exception for this exact reviewed path. No global trust setting changed. The PowerShell sandbox failed to start, so authorized commands ran outside it.

- Reviewed index and working candidates separately. Filename, token, key, credential URL and authorization pattern checks found no exposed secret. Matches inspected were placeholders, runtime values, scan patterns and test code. This is a limited scan. Local settings, auth files, keys, databases, environments, reports, backups and dependencies remain excluded. The new exclusions also cover npm and Python registry credentials, AWS settings and Codex state while retaining `.codex/config.toml` and example environment files.
- Final inventory covers 97 candidates. All 67 index entries match the backup, 36 have unstaged edits and 30 files are untracked. The full run scanned 96 files before this report was added. A final hygiene check covered all 97. Both `git diff --check` and `git diff --cached --check` passed. Git warned of possible LF to CRLF conversion. No ignored files were indexed.
- **Commit plan, subject to approval.** Recheck status, both diffs and individual new files. If authorizing a baseline plus a follow-up, first review the untouched 67-file index as the original foundation. After that initial commit, use a short feature branch for the reviewed Level 2 changes. Stage only explicitly reviewed paths, including new workflow, tool locks, tests and guides. Check the staged snapshot for secrets, ignored outputs and whitespace, rerun the suite, and have a second developer review it. Never commit the current index as the final toolkit. Obtain separate authorization for commits, remote setup and push. Protect a second copy on another device. There is no remote backup.

### Hosted CI

Local validation passed for [backend-quality.yml](../.github/workflows/backend-quality.yml) with checksum-verified actionlint 1.7.12 and the toolkit YAML test. Public GitHub tag lookups matched the workflow SHAs for checkout v7.0.1, setup-python v7.1.0 and setup-node v7.2.0. The workflow has path-filtered pushes and pull requests, manual dispatch, read-only contents, no persisted checkout credentials, Python 3.11, Node 24, Ubuntu and a 20-minute timeout.

1. Before any authorized push, confirm repository access, Actions policy and sufficient included runner minutes at ₹0. Stop if billing or paid capacity would be needed. A matching push or PR can trigger the job.
2. After authorized publication, inspect the run for the intended commit. If needed, once the workflow is on the default branch, use Actions → Backend quality → Run workflow and select the reviewed ref. Documentation-only changes can miss the path filters.
3. Confirm both setup steps, quality, starter and toolkit tests, persistence and native CLI checks in the Linux logs. Record URL, SHA, runner, counts and outcome. The workflow runs phases individually and does not gate on the online npm audit. **Hosted CI remains pending.**

### Stitch and production boundaries

The [FastAPI contract](../api/openapi.json) and [Stitch guide](STITCH_INTEGRATION.md) remain unchanged. No Stitch export exists in this toolkit. In-process tests cover schemas, CRUD, empty 204, authentication failures, invalid input, read-only access and CORS. **Real integration remains pending.** With an actual export, configure the exact origin and API base URL, approve browser authentication and test rendering, CRUD, refresh, two-user isolation, failures, expiry and sign-out in a browser. Django's session API remains separate. Basic auth is for the local demonstration. Mock 429 responses do not implement rate limiting. No production security assessment, deployment, GitHub permissions change or account switch was performed.
