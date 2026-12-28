# Level 3 resource catalog

Use the [JSON catalog](../resources/level3/catalog.json) as the source of truth. The [schema](../resources/level3/catalog.schema.json) requires purpose, sources, licensing and redistribution, installation, Python and Windows 11 compatibility, hardware, complexity, plan restrictions, access, security, offline fallback, review date, status and evidence for each resource. This extends the [original decisions](RESOURCE_SELECTION.md).

## Choose by requirement

| Resource and ID | When it earns a place | Setup estimate | Local evidence |
| --- | --- | --- | --- |
| [FastAPI](https://fastapi.tiangolo.com/) `fastapi` | Typed JSON APIs and Python processing for Stitch. | low | tested |
| [Django](https://docs.djangoproject.com/en/5.2/) `django` | Admin, relational CRUD and permissions. | low | tested |
| [SQLite](https://www.sqlite.org/whentouse.html) `sqlite` | One local database, low write contention, portable demo. | low | tested |
| [PostgreSQL](https://www.postgresql.org/download/windows/) `postgres` | Concurrent writers, shared state or required PostgreSQL SQL features. | medium | mock-tested |
| [Supabase](https://supabase.com/docs) `supabase` | Shared PostgreSQL, user-scoped REST and optional managed identity. | medium | mock-tested |
| [PocketBase](https://pocketbase.io/docs/) `pocketbase` | Single binary CRUD, identity and subscriptions for disposable prototypes. | medium | documented |
| [Appwrite](https://appwrite.io/docs) `appwrite` | Auth and storage platform when the team already knows the service. | high | documented |
| [Local identity](https://docs.djangoproject.com/en/5.2/topics/auth/default/) `local-auth` | Django sessions for browser users or FastAPI demo credentials on loopback. | low | tested |
| [Managed identity via Supabase Auth](https://supabase.com/docs/guides/auth) `managed-auth` | Only for mandatory provider login or delegated account management. | medium | documented |
| [HTTP polling](https://developer.mozilla.org/en-US/docs/Web/API/Window/setTimeout) `polling` | Occasional refresh with a tolerable delay. | low | documented |
| [Server-sent events](https://fastapi.tiangolo.com/tutorial/server-sent-events/) `sse` | Server push to a browser with no duplex channel. | medium | installed |
| [WebSockets](https://fastapi.tiangolo.com/advanced/websockets/) `websocket` | Duplex interaction, acknowledgements and live state. | medium | mock-tested |
| [Process-local cache](https://docs.python.org/3.11/library/functools.html) `local-cache` | Repeated pure reads within one worker. | low | installed |
| [Redis](https://redis.io/legal/licenses/) `redis` | Shared expiring cache across processes after measuring a bottleneck. | medium | mock-tested |
| [MQTT client](https://mqtt.org/mqtt-specification/) `mqtt` | Devices already publishing topics or requiring delivery QoS. | medium | mock-tested |
| [Eclipse Mosquitto](https://mosquitto.org/) `mosquitto` | Local broker for MQTT devices. | medium | documented |
| [Authenticated HTTP integrations](https://www.python-httpx.org/advanced/timeouts/) `httpx` | Trusted HTTPS APIs with bounded JSON payloads. | low | tested |
| [Local inference via Ollama](https://docs.ollama.com/windows) `ollama` | Small local inference when a licensed model fits available hardware. | high | mock-tested |
| [Digital twin state connector](https://json-schema.org/draft/2020-12) `twin` | Versioned readings from a trusted feed for visualization or replay. | low | tested |
| [OpenUSD scene mapping](https://openusd.org/release/api/class_usd_attribute.html) `openusd` | Map validated state to preselected scene properties when an actual USD consumer exists. | high | mock-tested |

Evidence snapshot on 28 December 2026, Windows 11 Pro x64, Python 3.11.9. The review date records when the entry was assessed. It does not certify every platform or future price. Read each entry's evidence field before relying on a status.

- **tested** covers only the named local behavior. HTTPX used a mock transport.
- **mock-tested** means the adapter ran against a test double. No live service or native driver is implied.
- **installed** indicates a detected module without a feature test. **documented** records design guidance. **unavailable** is reserved for an established missing capability in the target environment.
- Low complexity means an existing component or simple configuration. Medium adds a protocol, permissions or service boundary. High needs substantial provisioning, assets or hardware validation. These are estimates for an intermediate team. They are independent of the selector's time assumptions for preconfigured resources.

## ₹0 eligibility

| Choice | Evidence and decision |
| --- | --- |
| Local starters | Use existing equipment and disk. A license allowing local use does not pay for deployment or third-party data. |
| [Supabase Free](https://supabase.com/pricing) | Snapshot of 2 active projects, 500 MB database, 50,000 monthly active users, 5 GB egress and 1 GB files. Inactive projects can pause after one week. Check the actual organization, remaining allowance, mail limits and availability. [API key policy](https://supabase.com/docs/guides/api/api-keys) and [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security) require separate review. |
| [Appwrite](https://appwrite.io/pricing) | Free projects freeze on resource limits. Exact allowances remain unverified. Exclude from automatic selection. [Self-hosting](https://appwrite.io/docs/advanced/self-hosting/installation) calls for Docker Compose v2, two cores, 4 GB RAM and 2 GB swap. Check Docker entitlements and operational time first. |
| Third-party APIs, identity, hosting | Verify registration terms, payment requirements, data rights, rate limits and hard caps for the actual project on the day of use. Reject unknown charges or any need to enable billing. Use fixtures solely for rehearsal. |

## Distribution and hardware checks

- [Redis 8 licensing](https://redis.io/legal/licenses/) offers three alternatives with distinct obligations. Check the chosen release and license before distributing or offering a service. [Mosquitto](https://mosquitto.org/) and [Paho](https://github.com/eclipse-paho/paho.mqtt.python/blob/master/LICENSE.txt) have their own terms.
- [Ollama on Windows](https://docs.ollama.com/windows) needs at least 4 GB installation space before models. Check weight license, context memory, CPU or GPU latency and cold start with the actual artifact. Set [local-only mode](https://docs.ollama.com/faq) before use. Do not pull a model automatically.
- [OpenUSD licensing](https://github.com/PixarAnimationStudios/OpenUSD/blob/dev/LICENSE.txt) includes third-party terms. Check every scene, referenced layer and plugin. A [Python wheel](https://pypi.org/project/usd-core/26.11/) provides core bindings. It supplies no guarantee of rendering or simulation performance.
- [Optional wheel pins](../resources/level3/wheels.lock) record selected file hashes from PyPI. Recheck package licenses, vulnerabilities, Python ABI, OS and transitive metadata before refreshing. No software, assets, weights or credentials are bundled in the catalog. For another target, produce and verify its own hashes before installation.

For decisions use [selection policy](LEVEL3_SELECTION_POLICY.md). For setup and example calls see [usage](LEVEL3_USAGE.md). For executed checks see [validation](LEVEL3_VALIDATION_REPORT.md).
