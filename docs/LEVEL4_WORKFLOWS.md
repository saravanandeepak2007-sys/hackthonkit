# Level 4 workflows and rehearsal guide

Use one starter per project. Django with sessions, CSRF and SQLite is the shortest local path to the two-user browser workflow. FastAPI with SQLite is the separate choice for typed processing endpoints and loopback Basic authentication. Both use Python 3.11. Keep the backend budget at ₹0 and the six-hour target provisional. Agree on the actual project's architecture, permissions, API and owners before implementation.

## Select only the required pieces

Run from the toolkit root in PowerShell. Preview writes nothing. The sample destinations are siblings of the toolkit and must be absent before export.

```powershell
$fast = (Resolve-Path .\starters\fastapi-lite\.venv\Scripts\python.exe).Path
$django = (Resolve-Path .\starters\django-crud\.venv\Scripts\python.exe).Path
& $fast -m integrations.level3.selector resources/level4/cases/readings-csv.json
& $fast -m integrations.level3.selector resources/level4/cases/status-feeds.json
python scripts/create_project.py --starter django-crud --packs stitch --destination ..\ui-rehearsal --preview
python scripts/create_project.py --starter fastapi-lite --packs foundation files --destination ..\readings-demo --preview
```

Use `--approved` in place of `--preview` only after the owner approves the destination and design. Inspect `selection.json`, the generated README and the contracts. Overlapping adapter sources and pins are deduplicated. The generator checks exact pin conflicts and never installs software. Keep a project's secrets outside its tree. Use `config.example.json` for examples, never real keys.

| Optional pack | Choose for | Verified boundary and remaining work |
|---|---|---|
| [stitch](../packs/stitch/README.md) | Browser CRUD with Django | Selects auth and database. Local Chrome and synthetic JavaScript checks covered the session client. Integrate and retest a real export separately. |
| [postgres](../packs/postgres/README.md) | Preparing for concurrent writers | Exports the existing verified-TLS client and a separate loopback transaction probe. The ORM continues to use SQLite. PostgreSQL authentication, live SQL, schema migration and backup operations require separate evidence. |
| [supabase](../packs/supabase/README.md) | Read-only checks of managed per-user visibility | Two synthetic projections used a mocked transport. Hosted RLS and Auth remain pending. Use Django and SQLite offline. |
| [external-api](../packs/external-api/README.md) | Two fixed HTTPS status feeds | Mocked inventory and orders results. Approve exact origins, credentials, quotas and the provider contract before real requests. Use labelled fixtures offline. |
| [ai](../packs/ai/README.md) | Bounded text from an existing local Ollama model | Mock responses cover provider failure and recovery. Require usable local weights, rights, memory and an offline runtime. No model download or paid fallback. |
| [iot](../packs/iot/README.md) | Ordered MQTT temperature readings | Synthetic messages and a real SQLite transaction. Verify a broker, device ACLs, TLS, acknowledgements and reconnection separately. |
| [files](../packs/files/README.md) | Small UTF-8 CSV imports | Locally validated asset allowlist and bounded all-or-nothing parsing. The caller enforces the upload limit before buffering and owns the transaction. |
| [realtime](../packs/realtime/README.md) | One-way state updates | Local versioned SSE frame encoding. Authentication, replay storage, disconnects and an HTTP stream endpoint remain project work. Prefer polling for ordinary lists. |

The [generic documents](../resources/level4/cases/documents.json) and [generic provider](../resources/level4/cases/external-api.json) cases still require clarification. Only the narrow profiles above match the new import and aggregation contracts. The two status feeds require verified API access. Example readiness flags are synthetic. A blocked selection authorizes nothing.

[Adapter activation](LEVEL3_USAGE.md) is still available independently. For a pack that includes adapters, inspect `kit_adapters/requirements.lock` and compare it with the base lock before approving an installation. Its wheel hashes target Windows x64 CPython 3.11. Recheck wheel support on other platforms. The Django base lock excludes HTTPX. The ai, external-api and supabase packs declare it and its dependencies in the separate adapter lock. For exports with adapter pins, use the generated project interpreter to run check_dependencies.py. It compares installed versions with the selected pins and exits 1 on missing or mismatched packages. Review dependency_locks in selection.json before approving setup. Keep hash-checked adapter installation separate from starter setup. Run pip check and test the selected helpers in the target environment before using them. Keep the existing [API](../api/openapi.json) and [dashboard](../packs/auth/contracts/dashboard.json) contracts intact. Packs do not add public provider endpoints.

## Service gates

- **Alembic** — The approved disposable test used Alembic 1.18.4, Mako 1.4.3 and MarkupSafe 3.0.3 alongside the FastAPI pins. In a separately approved target environment, run `python check_migrations.py` from the generated Alembic project. Test refusal of unversioned tables, upgrades, drift, index rollback, baseline protection and restore. Use `python -m alembic current --check-heads` before starting the migrated entry point. See the [migration guide](../packs/alembic/README.md).
- **PostgreSQL** — Only after approval, use `python check_postgres.py --approved` in a postgres export with private local libpq authentication. It targets 127.0.0.1 port 5432 and the postgres database with temporary tables and rollback. It must fail closed without access. Never use an administrative fallback. A pass would establish only the scoped probe. See [probe contract](../packs/postgres/contracts/postgres.json).
- **Supabase** — Checked on 1 January 2027 against [Free pricing](https://supabase.com/pricing) and the [project quota FAQ](https://supabase.com/docs/guides/platform/billing-faq). The published Free limits include two active projects, 500 MB database size, 1 GB file storage, 50,000 monthly active users, 5 GB egress and 5 GB cached egress. Inactive Free projects can pause after one week. Check available capacity across owner and admin organizations and actual remaining quotas before selection. No account capacity has been verified here.
- **Hosted access** — Require explicit approval, the correct organization and an existing dedicated Free fixture with reviewed [row policies](https://supabase.com/docs/guides/database/postgres/row-level-security). Keep billing off. Use a [publishable key](https://supabase.com/docs/guides/api/api-keys) and two distinct short-lived user sessions held privately. Pass their two known IDs in order to the generated projection check. The helper performs only limited reads. Verify anonymous denial and permitted write policies independently. Stop on any quota, identity or policy uncertainty.

## Disposable dashboard demo

With the prepared Django interpreter and an approved `auth` or `stitch` export, run either command from the generated directory.

```powershell
& $django demo_dashboard.py
& $django demo_dashboard.py --serve
```

The default smoke check uses random temporary credentials, two checklists, cross-owner denials and a session-free restored copy. The interactive version prompts for two temporary passwords. Visit `http://127.0.0.1:8001/dashboard/` in separate browser profiles, sign in as alice and bob, edit and refresh, then sign out. Stop with Ctrl+C. Each run uses a fresh temporary database. Existing project files and inherited database paths are excluded from the demo. Never depend on this demo for durable data.

For persistent projects, stop writers first. Follow the [backup procedure](../packs/database/README.md) with the matching profile and new private paths. Verify account changes, revocations and ownership before reopening. A restore should require fresh login. Keep the source intact until the recovered copy passes the tests. Rehearse service failure with synthetic inputs. Never reset a shared database or use real customer data.

## Comparable rehearsals

From the toolkit root, run the checks with the prepared FastAPI interpreter. The CRUD check also uses the Django environment. Each run writes a unique ignored receipt under `reports/`. The scenario command includes project export and test setup, call and teardown. Total wall time also includes test discovery. No package setup or human implementation time is measured by this command.

```powershell
& $fast scripts/rehearse_level4.py
& $fast scripts/rehearse_level4.py --scenario crud
& $fast scripts/rehearse_level4.py --scenario ai
& $fast scripts/rehearse_level4.py --scenario iot
python scripts/verify_level4.py
```

Every scenario must start with a fresh export, produce the accepted result, reject the failure case, recover and protect its isolation boundary. Missing, skipped and failed tests cannot pass.

| Scenario | Accepted result | Failure and recovery | Isolation |
|---|---|---|---|
| CRUD | Login, create, read, edit and delete a private item | Stop and restart, restore a fresh copy and sign in again | Another owner sees 404. Revoked cookies fail. Original data remains intact. |
| AI | Bounded text result with the expected model | Reject oversized input and incomplete output. Report an unavailable model, then accept a healthy response | Only the fixed loopback target is permitted. Keep prompts synthetic. |
| IoT | Persist a versioned reading and encode a state event | Retry after failed persistence, reopen SQLite and reject replay | Refuse wrong assets, incorrect topics and retained messages. |

### Team measurements

Choose the same requirements, machine, dependency readiness and acceptance tests for baseline and toolkit trials. Label live and simulated dependencies separately and match them across trials. Assign A to APIs, B to data and permissions, C to integrations and D to frontend and acceptance. Use a fresh directory per trial. Start at brief handoff and stop after all checks or the time limit. Include setup, fixes and retests. Record each person's active intervals in whole seconds from the shared start. Count overlapping people independently. Include waiting in elapsed time. Record a failed trial even if no timing comparison is possible.

Copy this **illustrative input only** to a new ignored local report and replace every value with observations. Use `baseline` or `toolkit` for mode. Store no names or credentials.

```json
{
  "scenario": "crud",
  "mode": "toolkit",
  "elapsed_seconds": 600,
  "checks": {
    "fresh_start": true,
    "accepted_output": true,
    "rejected_input": true,
    "recovered": true,
    "isolated": false
  },
  "work": {"A": [[0, 240], [300, 480]], "B": [[0, 500]], "C": [[60, 300]], "D": [[180, 600]]}
}
```

Run `& $fast scripts/rehearse_level4.py --team-log reports/trial.json` to validate and total one record. Exit 0 means all gates passed. Exit 1 returns the JSON summary with a rejected trial. Exit 2 indicates an unreadable or malformed record. Keep raw receipts, agreed scope and evidence of every gate together. Compare accepted, equivalent trials only. Report elapsed and person-time changes separately, each relative to its own positive baseline. Define reuse separately by counting pre-agreed capabilities delivered unchanged out of all required capabilities. Track adaptations and new work separately. Repeat with comparable teams or alternate trial order to limit learning bias. No 50% conclusion follows from machine timings.
