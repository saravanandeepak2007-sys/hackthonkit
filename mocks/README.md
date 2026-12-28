# Local API mocks

From the repository root, run `python scripts/run_native.py` after [Level 2 setup](../docs/LEVEL2_USAGE.md). It imports the mock OpenAPI file with the installed Mockoon CLI, validates the saved native environment, checks live responses, then runs the Bruno collection against disposable FastAPI data. Both services use ephemeral loopback ports.

## Standalone mocks

Use one server at a time on `127.0.0.1:4010`. Stop with Ctrl+C.

- Run `python mocks/server.py` for a dependency-free browser mock. It accepts preflight requests from localhost and 127.0.0.1 on port 5173, validates sample POST and PUT input, and echoes synthetic values for item 1.
- Use the command below to serve fixed fixtures with Mockoon. Automatic CORS, templating, proxying, admin API and transaction file logging are disabled.

```powershell
node tools/node/node_modules/@mockoon/cli/bin/run.js start --data mocks/mockoon.json --hostname 127.0.0.1 --port 4010 --disable-admin-api --disable-log-to-file
```

Try `GET /health`, `GET` and `POST /api/v1/items`, then `GET`, `PUT` and `DELETE /api/v1/items/1`. Mocks are stateless and simulate authentication. Never send real credentials. A successful write does not change later reads.

| Query on /api/v1/items | Status |
| --- | --- |
| No query or `?scenario=success` on GET | 200 |
| `?scenario=validation` | 422 |
| `?scenario=unauthorized` | 401 with Basic challenge |
| `?scenario=forbidden` | 403 |
| `?scenario=missing` | 404 |
| `?scenario=rate-limited` | 429 with Retry-After |
| `?scenario=server-error` | 500 |

Use `/health?scenario=unavailable` for 503. These query switches exist only in mocks. The starter does not implement rate limiting.

## Contracts and clients

After an approved API change, regenerate the backend contract and mock import file using the FastAPI interpreter and `scripts/export_contract.py`. To refresh only the mock import file from the existing contract, run `python scripts/build_mock_contract.py`. Then run `python scripts/build_mockoon.py` to replace the generated native environment. Review the diff, including any regenerated IDs, and rerun verification. Direct OpenAPI import alone omits the custom scenario rules.

For desktop exploration, open `mocks/mockoon.json` in Mockoon or open `bruno/` in Bruno. The mock environment can be used for sample requests. The full collection expects a fresh FastAPI database with write and read-only accounts. The automated harness supplies `KIT_DEMO_USERNAME`, `KIT_READONLY_USERNAME` and `KIT_DEMO_PASSWORD` at runtime. Keep local overrides in ignored `bruno/environments/local.bru`. Only the native CLIs have been tested.
