"""Regression boundaries for generated integrations. No external accounts or service calls."""

import json
import runpy
import shutil
import subprocess
import sys
from unittest.mock import MagicMock

import pytest

from scripts.create_project import ROOT, assemble, generate


def test_stitch_module(tmp_path):
    target = tmp_path / "frontend"
    metadata = generate("django-crud", ["stitch"], target, approved=True)
    assert metadata["packs"] == ["database", "auth", "stitch"]
    assert not metadata["adapters"] and not (target / "kit_adapters").exists()
    with pytest.raises(ValueError):
        assemble("fastapi-lite", ["stitch"])
    node = shutil.which("node")
    assert node, "Use the Level 2 Node environment"
    subprocess.run(
        [node, str(ROOT / "tests/stitch_client.mjs"), str(target / "frontend/dashboard.mjs")],
        check=True,
        timeout=20,
    )


def test_postgres_probe_rolls_back(tmp_path):
    project = tmp_path / "pg"
    generate("fastapi-lite", ["postgres"], project, approved=True)
    script = project / "check_postgres.py"
    denied = subprocess.run([sys.executable, str(script), "--app"], capture_output=True, timeout=15)
    assert denied.returncode == 2 and b"--approved" in denied.stderr
    exercise = runpy.run_path(str(script))["exercise"]
    connection = MagicMock(autocommit=False)
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.rowcount = 0
    cursor.fetchall.return_value = [("Synthetic",)]

    class Orphan(Exception):
        sqlstate = "23503"

    def execute(sql, *args):
        if "Invalid" in sql:
            raise Orphan

    cursor.execute.side_effect = execute
    exercise(connection)
    connection.rollback.assert_called_once()
    assert all(
        "CREATE TEMP TABLE" in a.args[0]
        for a in cursor.execute.call_args_list
        if "CREATE" in a.args[0]
    )
    cursor.rowcount = 1
    with pytest.raises(RuntimeError, match="isolation"):
        exercise(connection)
    assert connection.rollback.call_count == 2
    connection.commit.assert_not_called()


def test_supabase_projection_with_synthetic_users(tmp_path, monkeypatch):
    import httpx

    project = tmp_path / "rls"
    generate("django-crud", ["supabase"], project, approved=True)
    monkeypatch.syspath_prepend(str(project))
    verify = runpy.run_path(str(project / "verify_projection.py"))["verify"]
    args = ("synthetic.supabase.co", "items", "sb_publishable_fixture", ["first", "second"], [1, 2])
    calls = []

    class Body(httpx.SyncByteStream):
        def __iter__(self):
            yield json.dumps([{"id": len(calls)}]).encode()

    def get(request):
        assert request.method == "GET" and request.url.query == b"select=id&limit=20"
        calls.append(request.headers["Authorization"])
        return httpx.Response(200, stream=Body(), headers={"Content-Type": "application/json"})

    transport = httpx.MockTransport(get)
    with pytest.raises(PermissionError, match="approval"):
        verify(*args, transport=transport)
    assert not calls
    assert verify(*args, approved=True, transport=transport)
    assert calls == ["Bearer first", "Bearer second"]
    calls.clear()
    with pytest.raises(PermissionError, match="projection"):
        verify(*args[:-1], [2, 1], approved=True, transport=transport)
