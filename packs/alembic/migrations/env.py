"""Online SQLite migrations only. Never stamp an unknown database."""

from alembic import context
from app import migration_metadata as migration_metadata
from app.core import Settings
from app.db import Base, connect
from sqlalchemy import inspect
from sqlalchemy.engine import make_url

if context.is_offline_mode():
    raise RuntimeError("A live local SQLite connection is required for the baseline check")
settings = Settings()
if make_url(settings.database_url).get_backend_name() != "sqlite":
    raise RuntimeError("This rehearsal targets SQLite only")
engine, _ = connect(settings.database_url, sqlite_timeout_ms=settings.sqlite_timeout_ms)
try:
    with engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=Base.metadata, render_as_batch=True
        )
        tables = set(inspect(connection).get_table_names())
        version = context.get_context().get_current_revision()
        if not version and tables - {"alembic_version"}:
            raise RuntimeError("Existing unversioned tables require a reviewed adoption plan")
        connection.commit()
        with context.begin_transaction():
            context.run_migrations()
finally:
    engine.dispose()
