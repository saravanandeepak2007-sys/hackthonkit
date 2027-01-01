"""Exercise migrations only against new, disposable SQLite databases."""

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from backup_sqlite import backup


def verify(path, revision):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT version_num FROM alembic_version").fetchall() != [(revision,)]:
            raise RuntimeError("Unexpected revision")
        if db.execute("SELECT owner_id,title,completed FROM items").fetchall() != [(1, "Saved", 0)]:
            raise RuntimeError("Migration data loss")
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise RuntimeError("Invalid owner reference")
        index = db.execute("PRAGMA index_info(ix_items_owner_completed)").fetchall()
        if [row[2] for row in index] != (["owner_id", "completed"] if revision == "0002" else []):
            raise RuntimeError("Unexpected index state")


def expect_refusal(action, reason):
    try:
        action()
    except RuntimeError as error:
        if reason not in str(error):
            raise
    else:
        raise RuntimeError("Unsafe migration accepted")


def check():
    config = Config(str(Path(__file__).with_name("alembic.ini")))
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ):
        root = Path(folder).resolve()
        legacy = root / "legacy.sqlite3"
        os.environ["KIT_DATABASE_URL"] = "sqlite:///" + legacy.as_posix()
        with closing(sqlite3.connect(legacy)) as db:
            db.execute("CREATE TABLE original(id INTEGER PRIMARY KEY)")
            db.execute("INSERT INTO original VALUES (1)")
            db.commit()
        expect_refusal(lambda: command.upgrade(config, "head"), "unversioned")
        with closing(sqlite3.connect(legacy)) as db:
            if db.execute("SELECT id FROM original").fetchall() != [(1,)] or db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall() != [("original",)]:
                raise RuntimeError("Legacy schema changed")

        path = root / "demo.sqlite3"
        os.environ["KIT_DATABASE_URL"] = "sqlite:///" + path.as_posix()
        command.upgrade(config, "0001")
        with closing(sqlite3.connect(path)) as db:
            db.execute("INSERT INTO users VALUES(1,'demo','unused',1)")
            db.execute("INSERT INTO items VALUES(1,1,'Saved',0)")
            db.commit()
        verify(path, "0001")
        snapshot = backup(path, root / "before.sqlite3", profile="fastapi")
        command.upgrade(config, "head")
        verify(path, "0002")
        command.check(config)
        command.downgrade(config, "0001")
        expect_refusal(lambda: command.downgrade(config, "base"), "Baseline removal")
        verify(path, "0001")
        command.upgrade(config, "head")
        verify(path, "0002")
        restored = backup(snapshot, root / "restored.sqlite3", profile="fastapi")
        verify(restored, "0001")
        os.environ["KIT_DATABASE_URL"] = "sqlite:///" + restored.as_posix()
        command.upgrade(config, "head")
        command.check(config)
        verify(restored, "0002")
        verify(snapshot, "0001")
        print("Migration, refusal, drift and recovery rehearsal passed")


if __name__ == "__main__":
    check()
