import pytest
from app.foundation import FoundationSettings, build
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text


@pytest.mark.parametrize(
    "origin", ["*", "https://*.invalid", "https://user@demo.invalid", "http://localhost:3000/path"]
)
def test_cors_requires_origin(origin):
    with pytest.raises(ValidationError):
        FoundationSettings(cors_origins=[origin], _env_file=None)


def test_readiness_and_timeout(tmp_path):
    settings = FoundationSettings(
        database_url="sqlite:///" + (tmp_path / "ready.sqlite3").as_posix(),
        sqlite_timeout_ms=1700,
        _env_file=None,
    )
    with TestClient(build(settings, initialize_schema=False)) as client:
        assert client.get("/health").status_code == 200
        unavailable = client.get("/ready")
        assert unavailable.status_code == 503
        assert unavailable.json() == {"detail": "Database unavailable"}
    app = build(settings)
    with TestClient(app) as client:
        assert client.get("/ready").json() == {"status": "ok"}
        with app.state.sessions() as db:
            assert db.scalar(text("PRAGMA busy_timeout")) == 1700
    with pytest.raises(ValidationError):
        FoundationSettings(sqlite_timeout_ms=0, _env_file=None)


@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:",
        "http://localhost:08000",
        "http://localhost:80",
        "http://UPPER.invalid",
        "http://localhost#",
        "https://127.0.0.1:",
    ],
)
def test_reject_noncanonical_origins(origin):
    with pytest.raises(ValidationError):
        FoundationSettings(cors_origins=[origin], _env_file=None)


def test_partial_schema_is_not_ready(tmp_path):
    settings = FoundationSettings(
        database_url="sqlite:///" + (tmp_path / "partial.db").as_posix(), _env_file=None
    )
    app = build(settings, initialize_schema=False)
    with TestClient(app) as client:
        with app.state.engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE TABLE items(id INTEGER, owner_id INTEGER, title TEXT, completed BOOLEAN)"
                )
            )
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503
        with app.state.engine.begin() as connection:
            connection.execute(text("CREATE TABLE users(id INTEGER, username TEXT)"))
        assert client.get("/ready").status_code == 503


@pytest.mark.parametrize(
    "origin",
    [
        "https://bad%host",
        "https://.",
        "http://127.1",
        "http://0127.0.0.1",
        "https://a..b",
        "http://0x7f000001",
        "http://2130706433",
        "https://-bad.local",
        "https://host.999",
        "http://[0:0:0:0:0:0:0:1]",
        "http://[fe80::1%25eth0]",
    ],
)
def test_malformed_host_rejected(origin):
    with pytest.raises(ValidationError):
        FoundationSettings(cors_origins=[origin], _env_file=None)


def test_supported_origin_forms():
    origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://one-two.example",
        "http://[::1]:8080",
    ]
    assert FoundationSettings(cors_origins=origins, _env_file=None).cors_origins == origins
