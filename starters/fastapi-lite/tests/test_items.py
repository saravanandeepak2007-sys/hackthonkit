import secrets
import sys

import pytest
from app import manage
from app.db import Base, connect
from app.items import page, write_transaction
from app.models import Item, User
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError


def test_owner_filtered_page_and_rollback(tmp_path):
    engine, sessions = connect("sqlite:///" + (tmp_path / "items.sqlite3").as_posix())
    try:
        Base.metadata.create_all(engine)
        with sessions() as db:
            alice, bob = [User(username=name, password_hash="unused") for name in ("alice", "bob")]
            with write_transaction(db):
                db.add_all([alice, bob])
                db.flush()
                for owner, title, done in [
                    (alice, "1", True),
                    (bob, "2", True),
                    (alice, "3", False),
                    (alice, "4", True),
                ]:
                    db.add(Item(owner_id=owner.id, title=title, completed=done))
            assert [row.title for row in page(db, alice, 1, 1, completed=True)] == ["4"]
            with pytest.raises(IntegrityError), write_transaction(db):
                db.add(Item(owner_id=alice.id, title="rollback"))
                db.flush()
                db.add(Item(owner_id=-1, title="missing owner"))
            assert [row.title for row in page(db, alice, 10, 0)] == ["1", "3", "4"]
    finally:
        engine.dispose()


def test_provisioning_respects_existing_schema(tmp_path, monkeypatch):
    url = "sqlite:///" + (tmp_path / "managed.sqlite3").as_posix()
    monkeypatch.setenv("KIT_DATABASE_URL", url)
    monkeypatch.setattr(
        sys, "argv", ["manage", "create-user", "--existing-schema", "--username", "demo"]
    )
    password = secrets.token_urlsafe(20)
    monkeypatch.setattr(manage.getpass, "getpass", lambda prompt: password)
    with pytest.raises(SystemExit) as exc:
        manage.main()
    assert exc.value.code == 2
    engine, sessions = connect(url)
    try:
        assert inspect(engine).get_table_names() == []
        Base.metadata.create_all(engine)
        manage.main()
        with sessions() as db:
            assert db.scalar(select(User.username)) == "demo"
    finally:
        engine.dispose()


@pytest.mark.parametrize("dialect", ["sqlite", "sqlite+pysqlite"])
def test_sqlite_driver_settings(tmp_path, dialect):
    from sqlalchemy import text

    engine, sessions = connect(
        dialect + ":///" + (tmp_path / "owner.db").as_posix(), sqlite_timeout_ms=1700
    )
    try:
        Base.metadata.create_all(engine)
        with sessions() as db:
            assert db.scalar(text("PRAGMA foreign_keys")) == 1
            assert db.scalar(text("PRAGMA busy_timeout")) == 1700
            with pytest.raises(IntegrityError), write_transaction(db):
                db.add(Item(owner_id=71, title="no owner"))
            assert not db.scalars(select(Item)).all()
    finally:
        engine.dispose()
