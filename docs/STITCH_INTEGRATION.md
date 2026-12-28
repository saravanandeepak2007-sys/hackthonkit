# Stitch frontend integration

Use the exported frontend's actual framework. This guide creates no frontend and does not assume Stitch always produces the same project format.

For Vite, run `python mocks/server.py` for browser preflight support. Use an ignored local `.env.local` with `VITE_API_BASE_URL=http://127.0.0.1:4010` for this mock, then `http://127.0.0.1:8000` for FastAPI. The native Mockoon fixture has automatic CORS disabled. Restart the frontend dev server after changing env configuration. Other frameworks have different public-variable conventions. Public variables must never contain secrets, service-role keys or passwords.

Agree on `api/openapi.json` before implementation. An item input is `{ "title": "Synthetic task", "completed": false }`; output adds integer `id`. Titles are trimmed and limited to 1-120 characters. POST returns 201, DELETE 204 (no JSON), invalid input 422, failed auth 401, disallowed writes 403, missing or other-owner records 404, unexpected errors 500. Django's read-only API is a distinct contract.

Illustrative Vite/TypeScript helper (adapt to the approved authentication model):

```typescript
const base = import.meta.env.VITE_API_BASE_URL;
export async function api(path: string, options: RequestInit = {}) {
  const response = await fetch(`${base}${path}`, {
    ...options,
    signal: options.signal ?? AbortSignal.timeout(10000),
    headers: { "Content-Type": "application/json", ...options.headers },
  });
  const body = response.status === 204 ? undefined : await response.json();
  if (!response.ok) throw { status: response.status, detail: body?.detail };
  return body;
}
// await api('/api/v1/items', {method: 'POST', body: JSON.stringify({title: 'Synthetic task'})});
```

FastAPI's sample requires an Authorization header supplied at request time. For a local manual test use the Swagger Authorize dialog. A real Stitch browser integration needs an approved session/CSRF or identity-provider design; Basic auth is a starter demonstration, and credentials must never be embedded in source or persisted in localStorage. With Django sessions, prefer same-origin hosting/dev proxy, keep CSRF protection, and send the CSRF token on writes. Cross-origin cookie setups need explicit trusted origins and secure cookie configuration.

CORS defaults permit only localhost/127.0.0.1 port 5173. Configure exact origins using KIT_CORS_ORIGINS. Scheme, hostname and port must match; CORS cannot grant data permissions. Do not combine wildcard origins and credentialed cookies. HTTPS frontend requires HTTPS backend outside local development.

Show a loading state, disable repeat submissions, handle empty lists, and clear loading state in finally. Distinguish network/timeouts from HTTP failures; map 422 to fields, 401 to sign-in, 403 to permissions, 404 to missing state, and 500 to a generic retry message. Use text rendering for server messages. Respect Retry-After on 429; retry only safe/idempotent requests with bounded backoff. Rate limiting is simulated in mocks, not implemented by this starter.

Use `?scenario=validation`, `unauthorized`, `forbidden`, `missing`, `rate-limited`, or `server-error` on the mock collection route. Remove scenario query parameters for real backend calls. Mocks are stateless: create/update returns an example but does not change later list results. Test stateful workflows against the real backend.

Optional WebSockets require an approved endpoint, message schema, authentication at connection/message boundaries, origin validation, reconnect/backoff and cleanup. Browser WebSocket cannot set arbitrary Authorization headers. Do not put long-lived credentials in URLs. No WebSocket route is shipped; use polling unless requirements justify adding one.

Integration completion means testing actual exported Stitch code against the real server: create/list/update/delete, refresh/persistence, two-user access isolation, invalid data, sign-out/session expiry and dependency failures. These browser checks remain unexecuted until a frontend exists.

Level 2 provides `tests/test_frontend_contract.py` as an executable substitute for contract/CORS/auth-boundary checks while a Stitch export is unavailable. It exercises JSON schemas, success/validation/auth failures, preflight origin handling and persistence-independent CRUD against temporary data. Run through `python scripts/verify.py`. It does not execute a browser or prove a real Stitch frontend integration.
