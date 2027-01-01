## FastAPI foundation

Start app.foundation:app with the starter's loopback Uvicorn command below. The Alembic profile uses app.migrated:app instead. The starter contract is in contracts/starter.json and the additional endpoint examples in contracts/ready.json.

Use KIT_SQLITE_TIMEOUT_MS=5000 (range 1..60000) for SQLite lock waits. Set KIT_CORS_ORIGINS to a JSON list of canonical lowercase HTTP(S) origins without paths, empty ports or default ports. Use ASCII DNS labels, dotted-decimal IPv4 or compressed bracketed IPv6 without a zone identifier. Keep KIT_DATABASE_URL private. /health checks database access. /ready also requires readable users and items tables. A missing users or items table or required column returns 503 without SQL details. The check does not certify migration history. Verify both routes and run pytest on the target machine. Use Basic auth only on loopback. Add domain services separately.
