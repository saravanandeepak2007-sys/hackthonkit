## Optional PostgreSQL

Starter persistence remains SQLite. kit_adapters.postgres.connect accepts explicit domain, database, role, password and CA path from trusted private settings. Its verified TLS connection, timeout and transaction lifetime are the caller's responsibility. Never embed credentials in source or URLs. Explicitly review migrations, least privilege, tenant permissions, concurrent writes and recovery before changing the ORM.

For a separately approved synthetic probe run python check_postgres.py --approved. It uses current libpq authentication for 127.0.0.1 port 5432, database postgres, temporary tables and rollback only. Use a dedicated non-admin role with CONNECT and TEMP and a private password file. Never supply a password on the command line. The standalone check supports an existing psycopg2 installation when Psycopg 3 is unavailable. The remote adapter requires Psycopg 3. See contracts/postgres.json. Mock evidence does not establish service access.
