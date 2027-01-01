"""Boundary checks on disposable Level 4 exports. No live services or installation."""

import json
import os
import runpy
import shutil
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event
from types import SimpleNamespace

import pytest
from jsonschema import Draft202012Validator

from integrations.level3 import activate
from integrations.level3.selector import load, select
from scripts.create_project import ROOT, generate
from scripts.rehearse_level4 import GATES


@pytest.fixture
def project(tmp_path, monkeypatch):
    for name in list(sys.modules):
        if name == "kit_adapters" or name.startswith("kit_adapters."):
            monkeypatch.delitem(sys.modules, name)
    path = tmp_path / "demo"
    generate("django-crud", ["iot", "supabase", "files"], path, approved=True)
    monkeypatch.syspath_prepend(str(path))
    yield path
    for name in list(sys.modules):
        if name == "kit_adapters" or name.startswith("kit_adapters."):
            sys.modules.pop(name)


@pytest.fixture
def sensor(project):
    feed = runpy.run_path(str(project / "device_feed.py"))["DeviceFeed"]
    message = SimpleNamespace(
        topic="demo/sensor_1/state",
        retain=False,
        payload=(project / "kit_adapters/state.example.json").read_bytes(),
    )
    return feed("sensor_1", 1), message


@pytest.mark.parametrize("failure", ["negative", "coroutine", "wrapped", "unexpected", "rollback"])
def test_retry_only_committed_reading(sensor, tmp_path, failure):
    feed, message = sensor
    path = tmp_path / "readings.sqlite3"
    with closing(sqlite3.connect(path)) as db, closing(sqlite3.connect(path)) as observer:
        db.execute("CREATE TABLE readings(revision INTEGER PRIMARY KEY)")

        def save(row):
            with db:
                db.execute("INSERT INTO readings VALUES (?)", (row["revision"],))

        async def later(row):
            save(row)

        def rollback(row):
            with db:
                db.execute("INSERT INTO readings VALUES (?)", (row["revision"],))
                raise OSError("cancel transaction")

        writer, error = {
            "negative": (lambda row: False, RuntimeError),
            "coroutine": (later, TypeError),
            "wrapped": (lambda row: later(row), TypeError),
            "unexpected": (lambda row: 1, TypeError),
            "rollback": (rollback, OSError),
        }[failure]
        with pytest.raises(error):
            feed.consume(message, writer)
        assert feed.revision == 1
        assert not observer.execute("SELECT * FROM readings").fetchall()
        assert feed.consume(message, save)["revision"] == feed.revision == 2
        assert observer.execute("SELECT * FROM readings").fetchall() == [(2,)]
        with pytest.raises(ValueError):
            feed.consume(message, pytest.fail)


def test_single_consumer_during_commit(sensor):
    feed, message = sensor
    entered, release = Event(), Event()
    writes = []

    def writer(row):
        entered.set()
        assert release.wait(5)
        writes.append(row)
        return True

    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(feed.consume, message, writer)
        try:
            assert entered.wait(5)
            with pytest.raises(RuntimeError, match="progress"):
                feed.consume(message, writes.append)
            assert feed.revision == 1 and not writes
        finally:
            release.set()
        event = pending.result()
        assert writes == [event]
        assert feed.revision == 2


@pytest.mark.parametrize(
    "relative,kind",
    [
        ("integrations/level3/mqtt.py", "link"),
        ("integrations/level3/twin.py", "directory"),
        ("resources/level3/config.example.json", "link"),
        ("resources/level3/state.example.json", "link"),
        ("resources/level3/state.schema.json", "hardlink"),
        ("resources/level3/wheels.lock", "link"),
        ("resources/level3", "parent"),
    ],
)
def test_unsafe_adapter_source_refused_before_export(tmp_path, monkeypatch, relative, kind):
    root = tmp_path / "toolkit"
    here, data = root / "integrations/level3", root / "resources/level3"
    for folder in (here, data):
        folder.mkdir(parents=True)
    for name in ("mqtt.py", "twin.py", "common.py", "__init__.py"):
        shutil.copyfile(activate.HERE / name, here / name)
    for name in ("config.example.json", "wheels.lock", "state.example.json", "state.schema.json"):
        shutil.copyfile(activate.DATA / name, data / name)
    monkeypatch.setattr(activate, "ROOT", root)
    monkeypatch.setattr(activate, "HERE", here)
    monkeypatch.setattr(activate, "DATA", data)
    candidate = root / relative
    outside = tmp_path / "outside"
    candidate.rename(outside)
    if kind == "directory":
        candidate.mkdir()
    elif kind == "hardlink":
        candidate.hardlink_to(outside)
    else:
        try:
            candidate.symlink_to(outside, target_is_directory=kind == "parent")
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                pytest.skip("Windows requires symlink permission")
            raise
    destination = tmp_path / "adapters"
    with pytest.raises(ValueError, match="source"):
        activate.plan(["mqtt"])
    with pytest.raises(ValueError, match="source"):
        activate.export(["mqtt"], destination, approved=True)
    assert not destination.exists()
    for approved in (False, True):
        with pytest.raises(ValueError, match="source"):
            generate("fastapi-lite", ["iot"], destination, approved=approved)
        assert not destination.exists()


@pytest.mark.parametrize(
    "expected", [[True, False], [1, False], [1.0, 0], ["", 1], ["x" * 129, 1], [1, 1]]
)
def test_invalid_expected_ids_rejected_before_io(project, expected, monkeypatch):
    verify = runpy.run_path(str(project / "verify_projection.py"))["verify"]

    def no_io(*args, **kwargs):
        pytest.fail("ID validation must precede the first request")

    monkeypatch.setitem(verify.__globals__, "list_ids", no_io)
    with pytest.raises(ValueError):
        verify("demo.supabase.co", "items", "fixture", ["user1", "user2"], expected, approved=True)


@pytest.mark.parametrize("actual", [[True, False], ["1", "0"], [1, 1]])
def test_projection_checks_type_and_distinct_fixtures(project, actual, monkeypatch):
    verify = runpy.run_path(str(project / "verify_projection.py"))["verify"]
    rows = iter(actual)
    monkeypatch.setitem(verify.__globals__, "list_ids", lambda *a, **kw: [next(rows)])
    with pytest.raises(PermissionError):
        verify("demo.supabase.co", "items", "fixture", ["first", "second"], [1, 0], approved=True)


@pytest.mark.parametrize("mode", ["profile", "feature", "missing_feature"])
def test_contradictory_external_api_brief(tmp_path, mode):
    req = json.loads((ROOT / "resources/level4/cases/status-feeds.json").read_bytes())
    schema = Draft202012Validator(load("requirements.schema.json"))
    assert schema.is_valid(req) and "external-api" in select(req)["recommended_packs"]
    if mode == "missing_feature":
        req["features"] = ["read"]
    else:
        req["external_api"] = "none"
        if mode == "feature":
            req.pop("api_profile")
    with pytest.raises(ValueError, match="api-aggregation"):
        select(req)
    assert not schema.is_valid(req)
    brief = tmp_path / "brief.json"
    brief.write_text(json.dumps(req))
    result = subprocess.run(
        [sys.executable, "-m", "integrations.level3.selector", str(brief)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 2 and "api-aggregation" in result.stderr and not result.stdout


@pytest.mark.parametrize("suffix", ["", "\n", "\r", "\r\n"])
def test_asset_schema_matches_quoted_csv(project, suffix):
    parse = runpy.run_path(str(project / "readings_csv.py"))["parse_readings"]
    schema = Draft202012Validator(
        json.loads((project / "contracts/files.schema.json").read_bytes())
    )
    asset = "sensor_1" + suffix
    data = f'asset,temperature_c\r\n"{asset}",20\r\n'.encode()
    expected = [{"asset": asset, "temperature_c": 20}]
    assert schema.is_valid(expected) is (not suffix)
    if suffix:
        with pytest.raises(ValueError, match="asset"):
            parse(data, {asset})
    else:
        assert parse(data, {asset}) == expected


@pytest.mark.parametrize("accepted,code", [(True, 0), (False, 1), (None, 2)])
def test_team_log_status(tmp_path, accepted, code):
    record = dict(
        elapsed_seconds=60,
        scenario="iot",
        mode="toolkit",
        work={"A": [[0, 55]]},
        checks={**dict.fromkeys(GATES, True), "isolated": accepted},
    )
    path = tmp_path / "record.json"
    path.write_text(json.dumps(record))
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/rehearse_level4.py"), "--team-log", str(path)],
        text=True,
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == code
    if code == 2:
        assert not result.stdout and "team log" in result.stderr
    else:
        assert json.loads(result.stdout)["accepted"] is accepted


@pytest.mark.parametrize("pack", ["supabase", "external-api", "ai"])
def test_django_http_locks_and_missing_packages(tmp_path, pack):
    path = tmp_path / "http"
    result = generate("django-crud", [pack], path, approved=True)
    assert result["dependency_locks"] == ["requirements.lock", "kit_adapters/requirements.lock"]
    assert (path / "requirements.lock").read_bytes() == (
        ROOT / "starters/django-crud/requirements.lock"
    ).read_bytes()
    pins = (path / "kit_adapters/requirements.lock").read_text().splitlines()
    assert {p.split("==")[0] for p in pins} == {
        "httpx",
        "httpcore",
        "certifi",
        "anyio",
        "h11",
        "idna",
        "typing-extensions",
    }
    assert all(" --hash=sha256:" in p for p in pins)
    assert "--require-hashes" in (path / "README.md").read_text(encoding="utf-8")
    # No site-packages, regardless of what is installed on the host.
    check = subprocess.run(
        [sys.executable, "-I", "-S", "check_dependencies.py"],
        cwd=path,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert check.returncode == 1
    assert all("Missing " + pin.split()[0] in check.stdout for pin in pins)


def test_django_generated_http_helpers_with_existing_pins(tmp_path):
    """No installation. Expose the prepared HTTP modules only to this child process."""
    from pathlib import Path

    import httpx

    env = {k: v for k, v in os.environ.items() if not k.startswith(("DJANGO_", "PYTHON", "KIT_"))}
    path = tmp_path / "django_http"
    generate("django-crud", ["supabase", "ai", "external-api"], path, approved=True)
    django = (
        ROOT
        / "starters/django-crud/.venv"
        / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    site = Path(httpx.__file__).resolve().parents[1]
    probe = ROOT / "tests/level4_django_http_probe.py"
    subprocess.run([django, "-I", probe, str(site)], env=env, cwd=path, check=True, timeout=40)


def test_dependency_preflight_detects_version_conflict(project, monkeypatch, capsys):
    check = runpy.run_path(str(project / "check_dependencies.py"))["main"]
    pins = json.loads((project / "selection.json").read_bytes())["dependency_pins"]
    monkeypatch.setitem(check.__globals__, "version", {**pins, "httpx": "0.0"}.get)
    assert check() == 1
    assert f"Expected httpx=={pins['httpx']}, found 0.0" in capsys.readouterr().out
