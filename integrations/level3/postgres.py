"""Pass keywords separately to Psycopg. The caller owns the connection context."""

from .common import IntegrationError, credential, host, identifier


def connect(domain, database, role, password, ca_file, *, factory=None):
    options = dict(
        host=host(domain),
        dbname=identifier(database),
        user=identifier(role),
        password=credential(password),
        sslmode="verify-full",
        sslrootcert=str(ca_file),
        connect_timeout=3,
        options="-c statement_timeout=5000 -c lock_timeout=2000",
    )
    if not ca_file:
        raise ValueError("A trusted CA is required")
    if factory is None:
        import psycopg

        factory = psycopg.connect
    try:
        return factory(**options)
    except Exception:
        raise IntegrationError("Database connection failed") from None
