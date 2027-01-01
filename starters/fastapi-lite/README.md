# FastAPI Lite

Run these commands from this starter directory, including when copied to another project:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m app.manage init-db
.\.venv\Scripts\python.exe -m app.manage create-user --username demo
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

User creation asks for a password interactively (minimum 12 characters), hashes it with pwdlib/Argon2 and refuses duplicates. No default user/password is shipped. `--read-only` creates a user who cannot write. Swagger's Authorize dialog accepts the credentials; do not store passwords in browser localStorage or Git.

Optional `.env`: copy `.env.example` to a new `.env` only if none exists. Pydantic settings load it from the starter directory, independent of working directory. The default SQLite file is also located there. `KIT_DATABASE_URL` overrides it; `KIT_CORS_ORIGINS` is a JSON list of exact allowed origins.

`/health` checks the database; `/docs` and `/openapi.json` describe the API. `/api/v1/items` supports GET/POST; `/api/v1/items/{item_id}` supports GET/PUT/DELETE. PUT replaces the full input. Only the owner can read/change/delete a record; cross-owner access returns 404. Input rejects unknown fields and blank/oversized titles. Collection results are bounded with limit/offset. Item IDs use signed 64-bit storage and offsets must fit a nonnegative signed 64-bit integer. Unrepresentable values return 422. A supplied completed field must be a JSON boolean. The 120-character limit applies to the submitted title including padding. It must contain non-whitespace text. Accepted titles are trimmed before storage.

SQLAlchemy 2 is chosen for explicit persistence models, mature transactions and flexibility; Pydantic remains the API boundary. SQLModel is a reasonable alternative, but mixing two ORM styles would add overhead. `create_all` establishes the initial schema only: review migrations (e.g. Alembic) before evolving an existing database. SQLite is suitable for low-concurrency local demos; multi-user write workloads may justify PostgreSQL.

Security boundary: Basic auth is a local demonstration, not a complete browser login system. Use HTTPS whenever credentials leave loopback. No registration/reset, brute-force throttling, session revocation, CSRF defense for browser-cached Basic auth, audit logging or production deployment is implemented. For a real browser project prefer reviewed sessions with CSRF or an established identity provider. CORS is not authorization. Rate-limit mock responses do not implement backend rate limiting.

The lockfile records the tested dependency set. `requirements.in` is for deliberate updates; rebuild a fresh environment, regenerate the lock and rerun all tests before accepting an update.
