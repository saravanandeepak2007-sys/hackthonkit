"""Phase 1.2 regressions against disposable databases and generated files."""

import json
import sqlite3
import subprocess
import sys
from contextlib import closing

import pytest
from jsonschema import Draft202012Validator

from integrations.level3.selector import load, select
from scripts.backup_sqlite import backup
from scripts.create_project import ROOT, assemble, generate


def test_generic_backup_without_starter_inference(tmp_path):
    source = tmp_path / "custom.db"
    with closing(sqlite3.connect(source)) as db:
        db.executescript("""
            CREATE TABLE users(id INTEGER PRIMARY KEY, email TEXT);
            INSERT INTO users VALUES(1,'demo@example.invalid');
        """)
    for profile in ("fastapi", "django", "auto"):
        with pytest.raises(ValueError):
            backup(source, tmp_path / profile, profile=profile)
    result = tmp_path / "copy.db"
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/backup_sqlite.py"),
            "--source",
            str(source),
            "--destination",
            str(result),
            "--profile",
            "generic",
        ],
        check=True,
        timeout=10,
    )
    with closing(sqlite3.connect(result)) as db:
        assert db.execute("SELECT * FROM users").fetchall() == [(1, "demo@example.invalid")]
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    with pytest.raises(FileExistsError):
        backup(source, result, profile="generic")


def test_generic_profile_retains_security_checks(tmp_path):
    source = tmp_path / "legacy.db"
    with closing(sqlite3.connect(source)) as db:
        db.executescript("""
            PRAGMA foreign_keys=OFF;
            CREATE TABLE django_session(session_key TEXT);
            INSERT INTO django_session VALUES('synthetic');
            CREATE TABLE users(id INTEGER PRIMARY KEY);
            CREATE TABLE items(owner INTEGER REFERENCES users(id));
            INSERT INTO items VALUES(9);
        """)
    dest = tmp_path / "clean.db"
    with pytest.raises(ValueError, match="foreign key"):
        backup(source, dest, profile="generic")
    assert not dest.exists()
    with closing(sqlite3.connect(source)) as db:
        db.execute("INSERT INTO users VALUES(9)")
        db.commit()
    backup(source, dest, profile="generic")
    with closing(sqlite3.connect(dest)) as snapshot, closing(sqlite3.connect(source)) as original:
        assert snapshot.execute("SELECT COUNT(*) FROM django_session").fetchone() == (0,)
        assert original.execute("SELECT COUNT(*) FROM django_session").fetchone() == (1,)


@pytest.mark.parametrize(
    "starter,required,requests",
    [
        (
            "fastapi-lite",
            ["alembic"],
            [
                ["database", "alembic"],
                ["alembic", "foundation"],
                ["foundation", "database", "alembic"],
            ],
        ),
        ("django-crud", ["auth"], [["database", "auth"], ["auth", "database", "auth"]]),
    ],
)
def test_equivalent_exports_are_identical(starter, required, requests):
    expected = assemble(starter, required)
    for request in requests:
        assert assemble(starter, request) == expected


def test_generated_default_pytest_runs_recovery(tmp_path):
    project = tmp_path / "demo"
    generate("fastapi-lite", ["database"], project, approved=True)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=project,
        check=True,
        capture_output=True,
        text=True,
        timeout=45,
    )
    assert "test_recovery.py::RecoveryTests::test_backup_restore" in result.stdout
    _, bare = assemble("fastapi-lite", [])
    assert b"test_recovery" not in bare["pytest.ini"]


def test_estimates_include_unpacked_work_and_time_limit():
    brief = load("cases/management.json")

    def decision(**kwargs):
        return select(dict(brief, **kwargs))

    local = decision()["options"][0]
    lan = decision(deployment="lan", connectivity="lan", ready=["tls"])["options"][0]
    hosted = dict(deployment="hosted", connectivity="internet", ready=["tls", "hosting"])
    remote = decision(**hosted)["options"][0]
    assert local["estimated_minutes"] == 210
    assert local["estimated_minutes"] < lan["estimated_minutes"] < remote["estimated_minutes"]
    assert remote["estimated_minutes"] == 210 + sum(remote["extra_minutes"].values())
    assert set(remote["extra_minutes"]) == {"deployment-hardening", "persistent-storage"}
    short = decision(hours=4, **hosted)
    assert short["blockers"] and not short["recommendation"]
    assert not any(o["within_time"] for o in short["options"])
    concurrent = decision(writes="concurrent", ready=["postgres"])["options"][0]
    assert concurrent["estimated_minutes"] == 255 + concurrent["extra_minutes"]["dashboard-crud"]
    public = decision(auth="none", features=["crud"], updates="manual")["options"][0]
    assert public["estimated_minutes"] == 165 + public["extra_minutes"]["public-endpoint"]


@pytest.mark.parametrize(
    "title,accepted",
    [
        (" " + "a" * 118 + " ", True),
        (" " + "a" * 120 + " ", False),
        (" \t\n ", False),
        ("\u2003", False),
        ("line\nbreak", True),
        ("x" * 120, True),
        ("x" * 121, False),
    ],
)
def test_published_title_limits(title, accepted):
    for name in ("api", "mocks"):
        contract = json.loads((ROOT / name / "openapi.json").read_bytes())
        schema = contract["components"]["schemas"]["ItemInput"]
        assert Draft202012Validator(schema).is_valid({"title": title}) is accepted
