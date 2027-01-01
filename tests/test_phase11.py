"""Regression checks for Phase 1.1, using only disposable projects and databases."""

import json
import sqlite3
import subprocess
import sys
import time
from contextlib import closing

import pytest
from openapi_spec_validator import validate

from integrations.level3.selector import load, select
from scripts.backup_sqlite import backup
from scripts.create_project import ROOT, assemble


@pytest.mark.parametrize("flag", ["--a", "--app"])
def test_approval_must_be_exact(tmp_path, flag):
    dest = tmp_path / "project"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/create_project.py"),
            "--starter",
            "django-crud",
            "--destination",
            str(dest),
            flag,
        ],
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == 2
    assert not dest.exists()


@pytest.mark.parametrize(
    "changes, gaps",
    [
        (dict(auth="none", features=["crud"], updates="manual"), {"public-endpoint"}),
        (dict(writes="concurrent", ready=["postgres"]), {"postgres", "dashboard-crud"}),
        (
            dict(deployment="hosted", connectivity="internet", ready=["tls", "hosting"]),
            {"deployment-hardening", "persistent-storage"},
        ),
        (dict(deployment="lan", connectivity="lan", ready=["tls"]), {"deployment-hardening"}),
    ],
)
def test_selector_surfaces_missing_capabilities(changes, gaps):
    decision = select(dict(load("cases/management.json"), **changes))
    assert not decision["implementation_authorized"]
    assert not decision["blockers"]
    for option in decision["options"]:
        assert gaps <= set(option["additional_work"])


@pytest.mark.parametrize(
    "schema",
    [
        "",
        "CREATE TABLE unrelated(id integer); CREATE TABLE users(id integer);",
        "CREATE TABLE p(id INTEGER PRIMARY KEY); CREATE TABLE c(id INTEGER REFERENCES p); INSERT INTO c VALUES (5);",
    ],
)
def test_invalid_snapshot_is_never_published(tmp_path, schema):
    source, dest = tmp_path / "bad.db", tmp_path / "copy.db"
    with closing(sqlite3.connect(source)) as db:
        db.executescript("PRAGMA foreign_keys=OFF;" + schema)
    with pytest.raises((ValueError, RuntimeError, sqlite3.DatabaseError)):
        backup(source, dest)
    assert not dest.exists()


def test_backup_lock_deadline_and_clean_retry(tmp_path):
    source, dest = tmp_path / "locked.db", tmp_path / "copy.db"
    with closing(sqlite3.connect(source)) as db:
        db.execute("CREATE TABLE entry(id INTEGER)")
        db.execute("BEGIN EXCLUSIVE")
        start = time.monotonic()
        try:
            with pytest.raises(TimeoutError):
                backup(source, dest, timeout=0.2)
        finally:
            db.rollback()
        assert time.monotonic() - start < 4
        assert not dest.exists()
    backup(source, dest)
    assert dest.exists()
    assert set(tmp_path.iterdir()) == {source, dest}


def test_restore_discards_preexisting_sessions_without_changing_source(tmp_path):
    source, restored = tmp_path / "snapshot.db", tmp_path / "restored.db"
    with closing(sqlite3.connect(source)) as db:
        db.executescript("""
            CREATE TABLE django_session(session_key TEXT, session_data TEXT, expire_date TEXT);
            INSERT INTO django_session VALUES ('synthetic', 'synthetic', '2099');
            CREATE TABLE auth_user(id INTEGER, username TEXT, password TEXT, is_active INTEGER);
            CREATE TABLE records_item(id INTEGER, owner_id INTEGER, title TEXT, completed INTEGER);
            INSERT INTO records_item VALUES (1, 1, 'saved', 0);
        """)
    backup(source, restored)
    with closing(sqlite3.connect(source)) as original, closing(sqlite3.connect(restored)) as copy:
        assert original.execute("SELECT COUNT(*) FROM django_session").fetchone() == (1,)
        assert copy.execute("SELECT COUNT(*) FROM django_session").fetchone() == (0,)
        assert copy.execute("SELECT title FROM records_item").fetchone() == ("saved",)


def test_dashboard_contract_and_instructions():
    _, files = assemble("django-crud", ["auth"])
    contract = json.loads(files["contracts/dashboard.json"])
    validate(contract)
    paths = contract["paths"]
    operations = [
        op for path in paths.values() for method, op in path.items() if method != "parameters"
    ]
    assert len({op["operationId"] for op in operations}) == len(operations)
    items = paths["/dashboard/api/items/"]
    detail = paths["/dashboard/api/items/{id}/"]
    assert "4096" in items["post"]["requestBody"]["description"]
    assert "text/html" in items["post"]["responses"]["403"]["content"]
    for method in ("put", "delete"):
        assert "412" in detail[method]["responses"]
        assert any(
            p["name"] == "If-Match" and not p["required"] for p in detail[method]["parameters"]
        )
    assert b"manage.py createsuperuser" not in files["README.md"]
    assert b"python init_env.py" in files["README.md"]
    assert b"--insecure" not in files["README.md"]


def test_generated_instructions_fail_closed_on_drift(monkeypatch):
    from scripts import create_project

    original = create_project.starter_files

    def changed(starter):
        files = original(starter)
        files["README.md"] = files["README.md"].replace(b"uvicorn app.main:app", b"other-server")
        return files

    monkeypatch.setattr(create_project, "starter_files", changed)
    with pytest.raises(ValueError):
        assemble("fastapi-lite", ["alembic"])


def test_native_inputs_are_isolated_and_reviewed(tmp_path):
    from scripts.native_env import copy_reviewed_inputs

    copy_reviewed_inputs(ROOT, tmp_path)
    assert len(list((tmp_path / "bruno").glob("*.bru"))) == 10
    assert (tmp_path / "bruno/environments/ci.bru").is_file()
    assert not (tmp_path / "bruno/environments/local.bru").exists()
    assert (tmp_path / "mocks/mockoon.json").is_file()
    (tmp_path / "bruno/environments/local.bru").write_text("ignored")
    (tmp_path / "bruno/health.bru").write_text("unreviewed")
    with pytest.raises(ValueError, match="Unreviewed"):
        copy_reviewed_inputs(tmp_path, tmp_path / "other")


def test_generated_windows_setup_with_crlf(monkeypatch):
    from scripts import create_project

    original = create_project.starter_files

    def windows(starter):
        files = original(starter)
        files["README.md"] = files["README.md"].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        return files

    monkeypatch.setattr(create_project, "starter_files", windows)
    _, files = assemble("django-crud", ["auth"])
    assert b"manage.py createsuperuser" not in files["README.md"]
    assert b"manage.py runserver 127.0.0.1:8001 --noreload" in files["README.md"]
