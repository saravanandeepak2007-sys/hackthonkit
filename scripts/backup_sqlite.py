"""Verified SQLite snapshots for offline recovery to a new, private path."""

import argparse
import math
import os
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path

TABLES = {
    "django": {
        "auth_user": {"id", "username", "password", "is_active"},
        "records_item": {"id", "owner_id", "title", "completed"},
        "django_session": {"session_key", "session_data", "expire_date"},
    },
    "fastapi": {
        "users": {"id", "username", "password_hash", "can_write"},
        "items": {"id", "owner_id", "title", "completed"},
    },
}


def verify_copy(db, profile):
    names = {
        name
        for (name,) in db.execute(
            "SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    }
    if not names:
        raise ValueError("No application tables in snapshot")
    if profile == "auto":
        if names.intersection(TABLES["django"]):
            profile = "django"
        elif names.intersection(TABLES["fastapi"]):
            profile = "fastapi"
    for table, required in TABLES.get(profile, {}).items():
        columns = {row[0] for row in db.execute("SELECT name FROM pragma_table_info(?)", (table,))}
        if table not in names or not required <= columns:
            raise ValueError(f"Missing {profile} table or columns: {table}")
    if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
        raise ValueError("SQLite integrity check failed")
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("Snapshot contains foreign key violations")
    if "django_session" in names:
        # Purge only the unpublished copy, including when copying a historical backup.
        db.execute("PRAGMA secure_delete=ON")
        with db:
            db.execute("DELETE FROM django_session")
        if db.execute("SELECT 1 FROM django_session LIMIT 1").fetchone():
            raise ValueError("Session invalidation failed")
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Session invalidation left broken references")


def backup(source, destination, *, profile="auto", timeout=15.0):
    if profile not in ("auto", "generic", *TABLES) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Expected a supported profile and a finite positive timeout")
    source, destination = Path(source).resolve(), Path(destination).absolute()
    if not source.is_file():
        raise FileNotFoundError(source)
    if os.path.lexists(destination):
        raise FileExistsError(destination)
    if source.stat().st_size == 0:
        raise ValueError("Empty SQLite file")
    deadline = time.monotonic() + timeout

    def progress(status, remaining, total):
        if time.monotonic() >= deadline:
            raise TimeoutError("SQLite backup timed out. Stop writers and retry.")

    # A private directory next to the destination keeps publication on one filesystem.
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".snapshot-") as folder:
        staged = Path(folder) / "snapshot.sqlite3"
        with (
            closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=0)) as original,
            closing(sqlite3.connect(staged)) as target,
        ):
            original.backup(target, pages=128, progress=progress, sleep=0.025)
            target.set_progress_handler(lambda: int(time.monotonic() >= deadline), 1000)
            try:
                verify_copy(target, profile)
            except sqlite3.OperationalError as exc:
                if time.monotonic() >= deadline:
                    raise TimeoutError("SQLite verification timed out") from exc
                raise
        progress(0, 0, 0)
        # Exclusive publication on NTFS and POSIX. Never replace an existing destination.
        os.link(staged, destination)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--destination", required=True)
    parser.add_argument(
        "--profile",
        choices=["auto", "generic", *TABLES],
        default="auto",
        help="Use generic for unrelated schemas. Integrity, foreign keys and session removal always apply.",
    )
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()
    print(
        "Verified backup:",
        backup(args.source, args.destination, profile=args.profile, timeout=args.timeout),
    )
