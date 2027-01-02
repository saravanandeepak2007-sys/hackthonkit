# Backend Acceleration Lab

A self-contained backend rehearsal lab alongside the existing toolkit. It combines a minimal FastAPI health API, a SQLModel-backed disposable CRUD mock, isolated Django/DRF CRUD and persistence fixtures, OpenAPI contract tests, a native-fetch TypeScript client generator, browser tests, and conservative local readiness checks. It does not replace toolkit applications or configure hosted services.

Production readiness is **UNVERIFIED**. Backend development time savings are **UNMEASURED**. [Recorded source verification](verification/LOCAL-VERIFICATION.md) describes a successful local run; it does not establish fresh-install or cross-platform success.

## Prerequisites and installation

Use an existing authorized installation of Python 3.11, uv, Node.js/npm, Git, and Codex CLI. The source run used Python 3.11.9 and Node 24.19.0. Lockfiles pin the Python and Node dependencies; preserve them. Windows PowerShell is the verified source environment. POSIX paths are supported by the tool resolver, but POSIX end-to-end behavior remains unverified.

Installation requires package registry and Playwright download access. No hosted Supabase project, credentials, Docker instance, paid API, billing, or deployment is needed. Fresh network installation was not performed during public-file preparation. Do not change execution policies if blocked.

From the repository root, enter this lab. These commands install already locked dependencies without upgrading locks or installing Hey API/Prism:

```powershell
Set-Location backend-acceleration-lab
$env:UV_CACHE_DIR = Join-Path (Get-Location).Path '.cache\uv'
$env:npm_config_cache = Join-Path (Get-Location).Path '.cache\npm'
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path (Get-Location).Path '.cache\playwright'
uv sync --locked --project fastapi-lab --python 3.11
if ($LASTEXITCODE -ne 0) { throw 'FastAPI installation failed.' }
uv sync --locked --project django-lab --python 3.11
if ($LASTEXITCODE -ne 0) { throw 'Django installation failed.' }
npm.cmd ci --prefix js-tools
if ($LASTEXITCODE -ne 0) { throw 'Browser/client installation failed.' }
npm.cmd ci --prefix supabase-cli
if ($LASTEXITCODE -ne 0) { throw 'Supabase CLI installation failed.' }
& '.\js-tools\node_modules\.bin\playwright.cmd' install chromium
if ($LASTEXITCODE -ne 0) { throw 'Chromium installation failed.' }
```

Use the same `PLAYWRIGHT_BROWSERS_PATH` in future terminals, or consistently use your existing approved default browser cache. Do not copy environments or authentication caches between machines/accounts. On POSIX, use `npm`, `js-tools/node_modules/.bin/playwright`, `.venv/bin/python`, and shell-appropriate environment assignments.

## Complete verification

From this lab directory, with loopback connections and termination of your own test processes permitted:

```powershell
& '.\fastapi-lab\.venv\Scripts\python.exe' -B -u verification\run.py --profile local
$labExit = $LASTEXITCODE
Get-Content verification\results\latest.json -Raw
Write-Output "Local verification exit code: $labExit"
```

On POSIX: `fastapi-lab/.venv/bin/python -B -u verification/run.py --profile local`.

Local mode exits 0 only when every required local check passes. The development-settings deployment check still emits its seven warnings and retains its raw FAIL result; only recognized warning-only evidence is advisory locally. Secure deployment tests, cleanup, contracts, and live checks remain mandatory. Any other failure, unexpected diagnostic, missing required evidence, or blocked check prevents success. `--profile strict` runs the same checks and also gates success on the development deployment diagnostic. Strict success does not establish production readiness.

The runner installs nothing. It uses disposable databases, dynamic loopback ports, Chromium, bounded Schemathesis runs, offline lock validation, and an isolated Git worktree. It stops only owned processes, verifies their ports, and checks source/lockfile preservation. A fresh checkout has no `django-lab/db.sqlite3`; absence is part of the preservation baseline. Results, compiled JavaScript, databases, and caches are ignored and stay local. The small OpenAPI schema and TypeScript source client are included and regenerated from the mock.

`LAB_TOOLS_ROOT` can explicitly select another authorized lab installation containing the two virtual environments and two Node dependency directories. Only installed tools are reused: APIs, fixtures, generated sources, databases, worktrees, and results remain in the current lab. Browser tests and tool checks honor this path. Leave it unset for ordinary installation. The runner never installs or synchronizes an environment.

## Individual workflows

- Health API: `fastapi-lab/.venv/Scripts/python.exe -m uvicorn main:app --app-dir fastapi-lab --host 127.0.0.1 --port 8000`.
- Disposable CRUD mock: `fastapi-lab/.venv/Scripts/python.exe -m uvicorn api:app --app-dir verification --host 127.0.0.1 --port 8001`. Its schema is at `/openapi.json`.
- Django: run `django-lab/.venv/Scripts/python.exe django-lab/manage.py migrate`, then the same interpreter with `django-lab/manage.py runserver 127.0.0.1:8002`. This creates an ignored local database. DRF CRUD examples are isolated in `verification/django_fixture/`; the stock Django project does not expose fixture routes.
- Client generation: run the FastAPI interpreter with `verification/export_schema.py verification/generated/openapi.json`, then `verification/generate_client.py verification/generated/openapi.json verification/generated/client.ts`. Compile with `js-tools/node_modules/.bin/tsc.cmd -p verification/tsconfig.json`. Generation makes no model/API call.
- The preserved `js-tools/smoke.spec.js` needs a separate FastAPI server on port 8000. The complete runner uses dynamic ports and its own browser cases. Package `npm test` scripts are placeholders, not the suite entry point.
- Supabase CLI is pinned tooling only. No project reference, credentials, infrastructure, or connection evidence is shipped. Hosted access needs separate authorization; this suite never verifies or modifies a hosted database.

Use Ctrl+C for manually started servers. Retain failure logs locally. If cleanup is denied, stop and inspect the recorded owned PID/port; do not terminate unrelated processes or relax policies.

## Security and limitations

Default Django settings are for local HTTP. The development secret comes from `DJANGO_LOCAL_SECRET_KEY` or is generated ephemerally in memory with a development prefix; without a stable externally supplied local secret, sessions do not survive restart. No original developer secret is distributed. [The deployment profile](django-lab/DEPLOYMENT.md) requires an environment-provided secret, hosts, a separate database, and explicit HTTPS-domain acknowledgment. Never deploy development settings or silence security checks.

The mock and DRF fixtures lack production authentication. The generator handles this lab's documented schema subset and rejects unsupported shapes; it is not a complete OpenAPI implementation with authentication, multipart handling, every serialization style, or runtime response validation. JavaScript numbers cannot exactly represent every signed 64-bit ID; boundary integration tests use decimal URL strings.

Dependency consistency is not a vulnerability audit. Actual TLS/proxies, production authorization/RLS, backups, hosted integrations, and account entitlements require separate verification. No production-readiness or measured time-saving claim follows from local tests.

## Persistent instructions

`AGENTS.md` is portable project guidance; never install it globally automatically. Start a fresh Codex session from this lab using existing authorized access. Without file reads or pasted instruction text, ask it to identify startup instructions and summarize the lab-scoped Hey API/Prism restriction. Report missing source paths as unverified. Applicable `AGENTS.override.md` files take precedence in their instruction location. Recheck after account, workspace, OS-profile, or `CODEX_HOME` changes. Local files and cloud permissions are separate; never copy authentication caches. No global configuration is shipped.
