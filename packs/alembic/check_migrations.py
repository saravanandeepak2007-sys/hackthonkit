"""Optional migration rehearsal in a fresh directory, after dependency approval."""

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from alembic import command
from alembic.config import Config
from backup_sqlite import backup


def check():
    config = Config("alembic.ini")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "demo.sqlite3"
        os.environ["KIT_DATABASE_URL"] = "sqlite:///" + path.as_posix()
        command.upgrade(config, "0001")
        with closing(sqlite3.connect(path)) as db:
            db.execute("INSERT INTO users VALUES(1,'demo','unused',1)")
            db.execute("INSERT INTO items VALUES(1,1,'Saved',0)")
            db.commit()
        snapshot = backup(path, Path(folder) / "before.sqlite3")
        command.upgrade(config, "head")
        command.check(config)
        command.downgrade(config, "0001")
        command.upgrade(config, "head")
        restored = backup(snapshot, Path(folder) / "restored.sqlite3")
        for source, revision in [(path, "0002"), (restored, "0001")]:
            with closing(sqlite3.connect(source)) as db:
                if db.execute("SELECT version_num FROM alembic_version").fetchone() != (revision,):
                    raise RuntimeError("Unexpected revision")
                if db.execute("SELECT title FROM items").fetchall() != [("Saved",)]:
                    raise RuntimeError("Migration data loss")
        print("Migration and recovery rehearsal passed")


if __name__ == "__main__":
    check()
