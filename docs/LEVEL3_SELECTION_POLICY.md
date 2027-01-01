# Level 3 selection policy and six-hour plan

**Purpose** — Decide what the smallest demonstrable workflow needs before anyone creates a project. The 24-hour event, 12-hour prototype and six-hour backend targets are planning constraints. No implementation or paid service is authorized by a brief, test result or recommendation.

## Gather evidence

Read [AGENTS.md](../AGENTS.md), [existing decisions](RESOURCE_SELECTION.md) and the [catalog](LEVEL3_RESOURCE_CATALOG.md). Identify what a user must actually be able to do. Record what may be deferred, who owns each part and what must still work without internet. Ask only about gaps that change the decision.

Copy a synthetic [case](../resources/level3/cases/) to a **separate private working location** and adapt it to the [brief schema](../resources/level3/requirements.schema.json). Use no names, credentials or business data. Unknown fields, a positive budget and a time allowance above six hours are rejected.

| Field | Meaning and evidence |
| --- | --- |
| category, features | The category describes the problem. Required capabilities drive choices. List read, CRUD, admin, ingestion, mandatory MQTT, inference, versioned state or a USD scene. List additional unmet needs in `unsupported_requirements`. Generic file processing and API aggregation require manual review. For a matching brief specify `file_profile` as `readings-csv` or `api_profile` as `two-status-feeds`. The two-feed profile requires the api-aggregation feature. That feature requires external_api set to required. Contradictory briefs are rejected before selection. Add 25 minutes for bounded CSV import or 15 minutes for aggregation on top of the HTTP client allowance. No other format or provider contract is implied. |
| monthly_active_users | Estimate distinct monthly users separately for managed authentication. Omitting this field blocks a managed-auth recommendation. Verify current [provider limits](https://supabase.com/pricing) and [MAU accounting](https://supabase.com/docs/guides/platform/manage-your-usage/monthly-active-users) before relying on the catalog. |
| users, writes | Peak simultaneous users, expected write contention, records, retention and durability. Use concurrent for sustained competing writes. More than 50 users triggers a rehearsal requirement. This is a planning threshold, never a SQLite capacity claim. |
| auth | none for public synthetic data only, demo for disposable loopback accounts, sessions for Django session and CSRF controls, managed for verified delegated login. Existing protected starter routes stay protected. A public route would need separate approval. |
| updates | manual, periodic, server push or single-channel duplex. Agree latency, replay, message limits and reconnect semantics. A browser consuming SSE with Basic auth needs a streaming HTTP client or a reviewed session design. |
| external_api, connectivity, deployment | A required API in this profile is internet-hosted. Record actual provider, quota, data terms, retention, uptime and hard spending cap outside the brief. Distinguish laptop-only, LAN and hosted exposure. |
| ram_gb, free_disk_gb, gpu, model_fit_verified | Enter available GiB and GPU availability. Below 4 GiB RAM or 2 GiB free, demonstrate headroom before proceeding. These are local caution thresholds. Specify true for model fit only after checking a local model's license, disk, memory and measured latency with the actual context. |
| ready | Each item asserts independent evidence on the target machine. Omit anything unknown. These flags never grant approval. |
| budget_inr, hours | Exactly zero and at most six elapsed hours. Reduce scope if prerequisite work would exceed the limit. |

**Readiness evidence** must cover the exact dependency. For broker verify local Mosquitto, client credentials, ACLs and delivery. For postgres verify an available local server, migrations, TLS and write workload. For scene verify accessible assets, USD bindings and attribute types. For identity, api and hosting independently verify the actual provider, ₹0 account policy, remaining quotas, permissions, connectivity and fallback. For hosting include persistent single-instance storage if selecting SQLite. For tls verify the endpoint and certificate. For load-test use results for this hardware and workload. A synthetic true value is valid only for the exercise. A physical simulation, control loop or renderer needs an independent budget and safety review. State replay alone does not simulate physics.

## Compare and decide

1. Eliminate any option that misses a must-have, relies on an unverified external prerequisite, incurs additional spending or cannot fit the timebox. Missing service or model evidence leaves the recommendation empty. A required remote identity or live API cannot be satisfied offline by mock data.
2. The [selector](../integrations/level3/selector.py) compares FastAPI and Django foundations. It restricts session or admin requirements to Django. Periodic clients can use polling or SSE. Push clients can use SSE or WebSockets. Duplex requires a socket. The Django starter lacks an ASGI streaming configuration and a socket stack. SSE requires extra work, and Django sockets are excluded from automated estimates. Where fewer than two combinations fit, the tool stops for manual comparison or scope review.
3. Keep one modular backend. Prefer SQLite for light writes. Add PostgreSQL only for required write semantics and demonstrated readiness. Try direct reads, then bounded local caching, before shared Redis. Select MQTT only when required by the device protocol. A telemetry state contract can be used without a broker or USD scene. Never infer a model requirement from an AI label.
4. Rank the qualifying choices by estimated elapsed effort as a proxy for simplicity. Compare operational burden, developer familiarity, licensing, fallback fidelity, security and data loss risks. Record an explicit decision if manual evidence changes the ranking. Do not treat the returned options as approved, especially when blockers are present.
5. Present at least two genuinely feasible choices with time ranges, assumptions, failure behavior, fallback and rejected infrastructure. If evidence is missing, report the specific decision needed. Obtain explicit approval for the architecture, starter, integration boundaries and sensitive operations. Reuse prior approval only within its scope.

### Using the pack recommendations

Review the starter, pack list, evidence, additional work and fallbacks for each option. A blocked brief has no recommended packs. Public access needs a separately approved endpoint. Django CRUD without the dashboard pack requires implementing browser writes. Network exposure requires deployment hardening, and hosted SQLite needs persistent storage. The time check includes planning allowances for these tasks in `extra_minutes`. Allow 20 minutes for a public endpoint, 30 for dashboard CRUD, 40 for deployment hardening and 20 for persistent storage when listed in `additional_work`. Revisit these estimates before accepting the budget. Resources already estimated below are counted once. The [Level 4 guide](LEVEL4_PHASE1.md) describes the local export and two-user rehearsal. The [optional workflows](LEVEL4_WORKFLOWS.md) bundle selected adapter sources. Provider access, integration work and activation remain separate decisions.

### How estimates work

These are heuristic minutes for an intermediate team with prerequisites ready. The program starts from 140 minutes for a thin FastAPI workflow or 155 for Django. Add 25 for CRUD, 20 for demo or local auth, 55 for managed identity, 45 for PostgreSQL, 35 for external HTTP, 50 for inference, 50 for messaging with broker, 15 for state validation, 35 for USD and 20 for non-MQTT ingestion. Periodic polling adds 10, SSE 40 plus 35 on Django, and sockets 60. A zero increment means work is already included in the starter estimate. Leave the difference to six hours for integration surprises. Re-estimate for unfamiliar services, hardware setup, multiple workflows or production requirements.

## Six-hour backend rehearsal

The following windows are elapsed **estimates**, shared by four developers. Do not start implementation until the architecture is approved. Freeze paths, request and response schemas, errors, authentication, permissions, CORS, module ownership and Git workflow before parallel implementation.

| Window | Developer 1 · API lead | Developer 2 · data and identity | Developer 3 · integration | Developer 4 · Stitch and QA |
| --- | --- | --- | --- | --- |
| 00:00–00:30 | Define one success journey and compare stacks | Confirm users, data and writes | Verify hardware, terms, quotas and offline fallback | Inspect actual Stitch export, origins and demo sequence |
| 00:30–00:45 | Present options and obtain approval | Agree schema and auth | Agree provider and failure contracts | Freeze OpenAPI, examples and acceptance tests |
| 00:45–01:30 | Copy approved starter to a new project | Configure DB and first migration | Preview only approved adapters, rehearse mocks | Wire mock base URL and error states |
| 01:30–03:00 | Implement essential endpoints | Enforce ownership, auth and transactions | Connect one approved dependency or local equivalent | Exercise CRUD, validation and auth with synthetic users |
| 03:00–04:00 | Integrate and review contract drift | Check cross-user denial and persistence | Exercise timeout, outage and offline path | Switch Stitch to real API, verify CORS, empty 204 and refresh |
| 04:00–05:00 | Run unit and integration tests | Restore disposable backup, check migrations | Run protocol doubles and approved live checks separately | Browser walkthrough, invalid inputs, logout and permissions |
| 05:00–06:00 | Freeze scope, fix blockers | Verify restart and demo data | Rehearse service loss and fallback | Repeat working demo, document evidence and gaps |

At hour 6, demonstrate the essential journey from a clean restart. If the actual frontend is missing, record the HTTP demonstration and keep browser acceptance pending. Use hours 6–12 for integrated prototype work, then reserve the remainder of the event for rehearsal, fixes and submission. No automatic commits, deployments or hosted changes.
