from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


def connect(url):
    engine = create_engine(
        url, connect_args={"check_same_thread": False} if url.startswith("sqlite:") else {}
    )
    if url.startswith("sqlite:"):

        @event.listens_for(engine, "connect")
        def sqlite_options(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=5000")

    return engine, sessionmaker(engine, expire_on_commit=False)


def session(request):
    # Dependency declaration is in api.py to keep this module framework-independent.
    with request.app.state.sessions() as db:
        yield db
