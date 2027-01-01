from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


def connect(url, *, sqlite_timeout_ms=5000):
    sqlite = make_url(url).get_backend_name() == "sqlite"
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False, "timeout": sqlite_timeout_ms / 1000}
        if sqlite
        else {},
    )
    if sqlite:

        @event.listens_for(engine, "connect")
        def sqlite_options(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

    return engine, sessionmaker(engine, expire_on_commit=False)


def session(request):
    # Dependency declaration is in api.py to keep this module framework-independent.
    with request.app.state.sessions() as db:
        yield db
