# Level 4 Phase 1 · Local backend foundations

Start with one workflow and one starter. The browser rehearsal uses Django sessions, CSRF and SQLite. The separate FastAPI starter uses Basic authentication for loopback API demonstrations. Both retain their original routes and data models. Use synthetic data throughout.

## Preview a project

Run from the toolkit root in PowerShell. The selector uses the prepared FastAPI interpreter for JSON Schema validation. The generator uses the standard library.

```powershell
$py = ".\starters\fastapi-lite\.venv\Scripts\python.exe"
& $py -m integrations.level3.selector resources/level3/cases/management.json
python scripts/create_project.py --starter django-crud --packs auth --destination ..\dashboard-demo --preview
python scripts/create_project.py --starter fastapi-lite --packs foundation database --destination ..\api-demo --preview
```

Review the [selection policy](LEVEL3_SELECTION_POLICY.md), blockers, estimates, fallbacks, remaining work and evidence. Four Level 3 examples cover AI, management, IoT and digital twins. The [documents](../resources/level4/cases/documents.json) and [external API](../resources/level4/cases/external-api.json) examples intentionally return exit 2. These briefs leave the provider or file contract unspecified. For the supported narrow profiles see [Level 4 workflows](LEVEL4_WORKFLOWS.md).

| Pack | Starter | Effect |
| --- | --- | --- |
| `auth` | Django | Adds the session dashboard in the generated copy and selects `database`. |
| `database` | Either | Includes the shared SQLite backup helper and a recovery test. |
| `foundation` | FastAPI | Adds exact-origin checks, a readiness endpoint, examples and tests. |
| `alembic` | FastAPI | Includes `foundation` and `database`. SQLite migration and recovery tested with a disposable installation. |

[Starter files](../resources/level4/starters.json) and [pack manifests](../resources/level4/packs.json) define the export. Preview is the default. The generator resolves dependencies, checks paths and exact pin conflicts, and prints the resulting files. Matching pins alone cannot establish runtime compatibility. The destination must be absent, outside the toolkit, with an existing parent. Review any partial export after an I/O failure and retry in a fresh directory.

For an approved architecture and destination, replace `--preview` with `--approved` on **one** generator command. This writes a standalone copy with `selection.json`, instructions, contracts and tests. No installations, credentials, environments, database files or Git operations are included. The newer optional feature packs include just their selected [Level 3 adapters](LEVEL3_USAGE.md). Standalone adapter export remains available.

## Rehearse the two-user dashboard

In the generated Django directory, use a fresh PowerShell session without inherited `DJANGO_*` overrides and a prepared interpreter matching `requirements.lock`. This example uses the original toolkit environment. Real projects should use their own approved environment.

```powershell
$django = "D:\hackathon-backend-kit\starters\django-crud\.venv\Scripts\python.exe"
& $django init_env.py
& $django manage.py migrate
& $django manage.py create_dashboard_user alice
& $django manage.py create_dashboard_user bob
& $django manage.py test
& $django manage.py runserver 127.0.0.1:8001 --noreload
```

Run the initializer and account commands only once. Choose unique passwords at the prompts. Accounts have item permissions without staff privileges. Add `--read-only` for a viewer. No superuser is needed.

1. Open `http://127.0.0.1:8001/dashboard/` in separate browser profiles. Sign in as Alice and Bob. Create an item as Alice, edit its title, mark it complete and save.
2. Refresh both profiles. Alice should see her update. Bob should see an empty list. Automated tests also exercise direct reads, updates and deletes against another owner's item ID.
3. Restart the server and verify persistence. Stop it again before making a recovery copy. Use fresh paths in a private directory outside source control. The example assumes the default `demo.sqlite3` and a private parent directory.

```powershell
& $django backup_sqlite.py --source demo.sqlite3 --destination ..\snapshot.sqlite3 --profile django
& $django backup_sqlite.py --source ..\snapshot.sqlite3 --destination ..\restored.sqlite3 --profile django
$env:DJANGO_DB_PATH = (Resolve-Path ..\restored.sqlite3).Path
```

4. Always restore through the helper, including older snapshots. It clears sessions only from the new copy and validates tables, columns, integrity and foreign keys. Never open an old database directly as a recovery step. Before restarting, reconcile account, password and permission changes since the snapshot. Use NTFS or another local filesystem with hard links. The default 15-second deadline bounds lock waits.
5. After review, restart with `& $django manage.py runserver 127.0.0.1:8001 --noreload`. Sign in again, check ownership, then delete Alice's item on the restored copy. Sign out and verify `GET /dashboard/api/me/` returns 401. Stop the server and close this shell to discard its database override. The original file still contains Alice's record. Protect snapshots because they contain account data and password hashes. Historical copies may still contain sessions.

For a second editor, send the current ETag in If-Match and reconcile on 412. The browser does this for PUT and DELETE. Older callers without the header still use last-write-wins. Titles can contain internal line breaks. After a successful POST, X-Item-Offset identifies the record's page.

Use the [dashboard contract](../packs/auth/contracts/dashboard.json) for JSON routes. Login rotates the CSRF token. Send the current token with same-origin writes and use POST for logout. CSRF failures can return HTML 403. Clients cannot set ownership. The original `/api/v1/items` remains read-only in Django. The dashboard has no public signup, password recovery or login throttling. Keep it on loopback.

## Rehearse the FastAPI foundation

Follow the generated README in a separate directory. The `app.foundation:app` entry point preserves the starter paths and adds `GET /ready`. A successful `/health` confirms database access. Readiness requires the mapped columns of both users and items to be readable. Missing tables return 503 with a safe error. Configure exact HTTP(S) origins and `KIT_SQLITE_TIMEOUT_MS` between 1 and 60000 ms. The default is 5000 ms. Item queries filter by owner before pagination. Failed writes roll back.

The default SQLite setup creates the initial schema only. Django uses native migrations. The optional FastAPI [Alembic template](../packs/alembic/README.md) requires separate approval **before installation**. Its extra pins are isolated in `requirements-alembic.lock`. After approval, run `check_migrations.py` against disposable data in an isolated environment before adoption. Verify the current revision against the migration heads, provision users with `--existing-schema`, then start `app.migrated:app`. Existing unversioned databases require a reviewed transfer plan.

## Verify and hand off

```powershell
python scripts/verify_level4.py --preflight-only
python scripts/verify_level4.py
```

Preflight assembles supported pack requests in memory, compiles Python and parses JSON. Full verification includes the Level 2 runner, Level 3 tests, generated-project tests, HTTP restart and recovery, native Mockoon and Bruno, quality gates and Git hygiene. Generated-project tests use the corresponding starter interpreters. The browser walkthrough is separate. The native runners use disposable copies of the reviewed inputs in [the fixture manifest](../tools/node/reviewed-fixtures.json). Changes to fixtures require reviewing their content and updating the corresponding SHA-256 after normalizing CRLF to LF. The runner rejects changed inputs, uses temporary tool profiles and excludes local collections. This reduces exposure to open npm advisories. Only use trusted fixtures and a trusted checkout. The runner does not sandbox CLI code. Run the separate npm audit to check dependencies. Neither command installs packages or runs Alembic. Local reports are under `reports/`.

Before a real project starts, agree on contracts, permissions and four owners covering API, data and identity, integrations, and frontend verification. Keep project logic in the generated project. Hosted CI, live providers, PostgreSQL, Supabase RLS and a real Stitch frontend require separate checks. The later reuse rehearsal should compare time spent on the same accepted workflow with and without the packs, including setup, fixes and testing. The 50% reuse target remains unmeasured.
