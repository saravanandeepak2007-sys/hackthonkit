# Optional integrations

Templates only. No hosted account, SDK, server, billing or infrastructure is required by the toolkit. Do not copy this template over existing .env files.

Supabase: approve the need for managed auth/PostgreSQL/storage; check current Free quotas and pause behavior. Define tables, migrations and RLS using a reviewed schema. Use a publishable key plus an authenticated user's access token for user-scoped calls. Keep service-role/admin keys on the backend only. Test two users against RLS before connecting Stitch. Local replacement: Django auth, local SQLite/PostgreSQL and application-owned file storage.

Appwrite: check current plan/usage charges against the zero-budget constraint. Define project/database permissions and user sessions explicitly; never give frontend code server API keys. No self-hosted Docker stack is installed. Local replacement: Django's auth/admin and local persistence.

HTTPX: `http_adapter.py` demonstrates a fixed, configured HTTPS base URL, bounded raw JSON response size, timeouts, no redirects, no automatic mutation retries and Pydantic response validation. Use only a trusted allowlisted configuration URL; never pass a URL supplied by an API caller. No decompression is accepted. Pass tokens in headers, never URLs/logs. The local test double avoids live provider access.

PostgreSQL, WebSockets and MQTT remain optional designs. Approve and test necessary concurrency, message schemas, authentication and failure behavior before adding them. The selection guide explains when their setup cost is justified.
