# Level 3 usage

Start at the toolkit root in Windows PowerShell. The existing FastAPI environment supplies HTTPX, pytest and jsonschema. The selector and tests do not need an account, API key or live external service. The PowerShell wrapper uses Python on PATH. On another machine follow the [Level 2 setup guide](LEVEL2_USAGE.md) after approval for any installations.

## Discovery and selection

Codex should read [AGENTS.md](../AGENTS.md) and [backend-resource-selector](../.agents/skills/backend-resource-selector/SKILL.md), then follow the [selection policy](LEVEL3_SELECTION_POLICY.md) and [resource catalog](LEVEL3_RESOURCE_CATALOG.md). In another project, point Codex at an approved local toolkit checkout and ask it to read those files explicitly. A project outside the toolkit may not discover its skills automatically.

```powershell
$py = ".\starters\fastapi-lite\.venv\Scripts\python.exe"
& $py -m integrations.level3.selector resources/level3/cases/ai.json
& $py -m integrations.level3.selector resources/level3/cases/management.json
& $py -m integrations.level3.selector resources/level3/cases/iot.json
& $py -m integrations.level3.selector resources/level3/cases/twin.json
```

The CLI prints JSON. Exit 0 means options are available for review. Exit 2 means blockers or invalid input. Review the risks, exclusions, implementation assumptions and per-resource offline fallbacks. No command here generates an application. Never pass secrets or private data in a brief. When asking for a decision, give a short comparison and state which resources would be exported and why.

## Preview and activation

Preview is safe before approval. Both commands below show only modules and wheel pins. Use the native Python form if script execution is restricted. Do not change the machine execution policy.

```powershell
.\scripts\activate_level3.ps1 -Resources mqtt,twin
python -m integrations.level3.activate supabase
```

Supported export IDs are `postgres`, `httpx`, `supabase`, `websocket`, `mqtt`, `redis`, `ollama`, `twin` and `openusd`. The catalog also covers planning choices with no export. Preview explicit IDs only. Shared helpers are deduplicated. Selecting a client does not install a server.

**After architecture and export approval only**, choose a new importable package name inside an existing approved project outside this toolkit. Example syntax for exporting the state validator alone follows. Replace the example project directory locally.

```powershell
.\scripts\activate_level3.ps1 -Resources twin -ApprovedExport -Destination ..\approved_project\kit_resources
```

The destination must be absent and its parent must exist. The export contains selected source, relevant example settings, contract files where used, a filtered lock and local exclusions. Reference the package from the project root. No files are merged into either starter. Review any pre-existing project dependencies before integrating.

**Installation requires separate explicit permission.** For a different fresh destination and a trusted, already prepared local wheel directory, an example is shown below. Do not run unless both export and installation have been approved.

```powershell
.\scripts\activate_level3.ps1 -Resources postgres -ApprovedExport -Destination ..\approved_project\db_resources -ApprovedInstall -Wheelhouse D:\approved_wheels
```

- The optional installation path targets CPython 3.11.3 or later within 3.11 on Windows x64. It creates a fresh isolated `.venv` inside the export when dependencies exist. It requests only the explicit pinned wheels, offline, with hashes and no dependency resolution, then runs pip check. Use its interpreter for standalone integration probes. A project interpreter will not automatically see that environment. Resolve and review a combined project lock in a separate environment before use inside a starter.
- [wheels.lock](../resources/level3/wheels.lock) is an inventory. Never install it wholesale. No wheelhouse is shipped. Missing or inconsistent wheels must stop installation. Inspect any partial destination and choose a new name for a retry. Refresh pins only after checking compatibility, file hashes, security and licenses.
- Database servers, brokers, cloud projects, GPU tools, assets and weights require separate decisions. No scripts enable billing, download models, change account configuration or alter GitHub. Store real configuration only in protected runtime settings or ignored local files. Never send credentials through chat or commit them.

## Adapter cookbook

All examples use [synthetic settings](../resources/level3/config.example.json) and the [example event](../resources/level3/state.example.json). The [adapter tests](../tests/test_level3_adapters.py) contain runnable examples with mock transports, fake socket, broker, database, cache and USD objects. The snippets below show call shapes. Use injected doubles for rehearsal. Never use live tokens with test endpoints. The domains, tables, paths, model names and file paths are trusted **server configuration**. Never derive them from user input.

```python
from integrations.level3.selector import load
from integrations.level3 import twin

cfg = load("config.example.json")
event = load("state.example.json")
reading = twin.validate(event, **cfg["twin"])
```

An exported package omits the selector. Read its example JSON directly or use approved project configuration. Import individual modules from the export, for example `from kit_resources import twin`. For mock calls below, `mock` represents an HTTPX MockTransport with a raw streaming response, `factory` a test double, and `access` the server-authorized asset and last applied revision. See [tests](../tests/test_level3_adapters.py) for their definitions.

| Profile and interface | Failure and timeout behavior | Precautions |
| --- | --- | --- |
| postgres · `postgres.connect(**cfg["postgres"], password="synthetic", factory=factory)` | Connect 3 s, statement 5 s and lock 2 s. Connection failures raise IntegrationError. | Use a CA, verify-full, least privilege and parameterized statements. Use the returned connection as a context manager. Review migrations separately. |
| httpx · `httpx_client.get_json(**cfg["httpx"], token="synthetic", transport=mock)` | 2 s connect and 5 s per other phase. Reject redirects, non-200, compressed, malformed, oversized or non-object JSON. | Use a fixed allowlisted HTTPS host, never a caller URL. Validate endpoint-specific fields before use. |
| supabase · `supabase.list_ids(**cfg["supabase"], publishable_key="sb_publishable_example", user_token="fake-user", transport=mock)` | Same HTTP bounds. Require up to 20 rows each with only an ID. Denial and malformed data raise IntegrationError. | Pass a verified user access token and a publishable key. Never use service-role credentials. Test RLS with two accounts before approval for real use. |
| websocket · `await socket_state.exchange(socket, event, **access, **cfg["websocket"])` | 3 s shared async deadline for send and matching acknowledgement. Wrong acknowledgements, timeout or disconnect fail. | Caller verifies origin, identity and per-message permissions, enforces frame size, accepts and closes the ASGI socket. Choose WSS off loopback. No endpoint is added. |
| mqtt · `client = mqtt.configure(**cfg["mqtt"], password="synthetic", factory=factory)` | 3 s connect timeout. Async connect needs a supervised network loop. Publish waits up to 3 s for confirmation. A subscription ID only means queued. | Use broker ACLs, server certificate checks and one exact topic per asset. Enforce payload, queue and replay limits. |
| redis · `client = cache.client(**cfg["redis"], password="synthetic", factory=factory)` | Connect and socket limits 2 s each. `cache.read(client, "tenant", "key")` returns None on failure. `cache.write(client, "tenant", "key", "value", ttl=60)` returns False on failure. | Read from the authoritative store on miss. Require TLS, ACLs, tenant isolation and expiration. Never cache authority or use pickle. |
| ollama · `ollama.generate(**cfg["ollama"], transport=mock)` | Loopback only, 2 s connect, 20 s per other phase. Incomplete responses fail. Input bound 2,048 characters and generation request capped at 128 tokens. | Disable cloud features and preload an approved local model. Filter sensitive data. Treat generated text as untrusted data. No automatic tool use. |
| twin · `twin.validate(event, **cfg["twin"])` | Synchronous validation with no I/O or timeout. `twin.decode` accepts at most 2,048 bytes. Invalid fields and stale revisions fail. Wrong asset raises PermissionError. | [State v1](../resources/level3/state.schema.json) uses epoch milliseconds, monotonic per-asset revisions and synthetic Celsius readings. Compare and commit revisions atomically. Keep actuator commands out. |
| openusd · `openusd.apply_reading(attribute, event, **cfg["openusd"])` | Synchronous Set failure raises IntegrationError. No native cancellation guarantee. Enforce a deadline in a separate supervised process if required. | Bind an approved numeric Usd.Attribute and isolated edit layer before calling. No asset path from the payload. This sets a default attribute value without saving a file. |

For MQTT, after successful connection call `mqtt.subscribe(client, "sensor_1")` and check the matching SUBACK and reason codes within a project deadline. Validate `mqtt.receive(message, "sensor_1", 1)` before persisting. Publish via `mqtt.publish(client, event, "sensor_1", 1)` outside the network callback. Expect QoS 1 duplicates. Bound connection and subscription waits, disconnect and stop the loop on exit. Never assume a timeout means no delivery.

HTTP timeouts are per operation, not total request deadlines. Impose an overall deadline and concurrency limit in the host application. Surface generic errors and never log tokens, connection details, prompts or raw upstream payloads. Input errors raise ValueError and permission failures raise PermissionError. Missing optional drivers can raise ImportError until the approved local environment is ready.

## Validate and reuse

```powershell
& $py -m pytest -q tests/test_level3_selection.py tests/test_level3_adapters.py
python scripts/verify_level2.py
```

The full script discovers Level 3 tests through the existing toolkit suite. The QA scan includes new Python integration modules. No changes to the starter OpenAPI, mock contract or workflow are required. Follow the [Stitch guide](STITCH_INTEGRATION.md) for an actual export. Preserve the source, locks, tests, skills and guides together. Recreate environments locally. Account entitlements, personal service credentials and external repositories require separate authorization.

## State v1 compatibility correction

The state contract accepts mathematically integral JSON numbers such as 1.0 and
2.0 for version, revision and time_ms. The Python validator now normalizes these
fields to integers in its returned copy. Existing accepted events retain their
meaning and the input object remains unchanged. Booleans, nulls, fractional
numbers, missing fields and extra fields remain invalid.

Asset IDs contain 1 to 40 ASCII characters, start with a lowercase letter and
then contain only lowercase letters, digits, underscores or hyphens. The schema
now checks the absolute end of the string. This deliberately rejects trailing
newlines that the previous schema accidentally accepted and the runtime already
rejected. Producers relying on schema-only acceptance must remove that newline
before sending. State version remains 1 because valid runtime events and field
meanings are preserved.

Revision ranges from 1 through 9007199254740991 and time_ms from 0 through that
same maximum. Temperature ranges from -100 through 300 Celsius. Non-finite
numbers are outside JSON and are rejected by the decoder. Schema validation
checks event shape. The application separately enforces the authorized asset
and a revision greater than its stored last_revision, using an atomic update.
