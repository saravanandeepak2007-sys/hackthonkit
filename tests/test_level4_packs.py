import json

import pytest

from integrations.level3.selector import load, select
from scripts import create_project as projects
from scripts.new_project import ROOT


@pytest.mark.parametrize("name", ["ai", "iot", "management", "twin"])
def test_selector_packs_are_exportable(name):
    result = select(load(f"cases/{name}.json"))
    assert not result["blockers"]
    for option in result["options"]:
        preview, _ = projects.assemble(option["starter"], option["packs"])
        assert preview["packs"] == option["packs"]
        assert preview["evidence"] == option["pack_evidence"]
        assert set(option["resource_evidence"]) == set(option["resources"])
    if name == "management":
        assert result["recommended_packs"] == ["database", "auth"]
    if name == "ai":
        assert "ollama" in result["options"][0]["additional_work"]


@pytest.mark.parametrize(
    "monthly, users, ready, expected",
    [
        (None, 3, ["identity"], "monthly_active_users"),
        (50001, 3, ["identity"], "allowance"),
        (50000, 51, ["identity"], "load"),
        (50000, 51, ["identity", "load-test"], None),
    ],
)
def test_monthly_quota_separate_from_peak_load(monthly, users, ready, expected):
    req = dict(
        load("cases/ai.json"), auth="managed", connectivity="internet", users=users, ready=ready
    )
    if monthly is not None:
        req["monthly_active_users"] = monthly
    result = select(req)
    if expected:
        assert expected in " ".join(result["blockers"]) and not result["recommendation"]
    else:
        assert not result["blockers"] and result["recommendation"]


@pytest.mark.parametrize("case", ["documents", "external-api"])
def test_unimplemented_features_never_approved(case):
    req = json.loads((ROOT / f"resources/level4/cases/{case}.json").read_text())
    req["unsupported_requirements"] = ["payment"]
    result = select(req)
    assert not result["recommendation"] and not result["recommended_packs"]
    assert set(result["missing_requirements"]) == {"payment", *req["features"]}


@pytest.mark.parametrize(
    "starter,pack",
    [
        ("django-crud", "alembic"),
        ("fastapi-lite", "auth"),
        ("fastapi-lite", "../iot"),
        ("other", "auth"),
    ],
)
def test_unsupported_export_leaves_no_destination(tmp_path, starter, pack):
    with pytest.raises(ValueError):
        projects.generate(starter, [pack], tmp_path / "project", approved=True)
    assert not (tmp_path / "project").exists()


def test_export_refuses_toolkit_path():
    with pytest.raises(ValueError):
        projects.generate("django-crud", ["auth"], ROOT / "nested-project")


def test_optional_migration_export_without_install(tmp_path):
    path = tmp_path / "demo"
    preview = projects.generate("fastapi-lite", ["alembic"], path)
    assert preview["packs"] == ["foundation", "database", "alembic"]
    assert preview["evidence"]["alembic"] == "local-tested"
    assert "check_migrations.py" in preview["files"]
    assert "alembic" in preview["dependency_pins"]
    assert not path.exists()
    projects.generate("fastapi-lite", ["alembic"], path, approved=True)
    assert {f.relative_to(path).as_posix() for f in path.rglob("*") if f.is_file()} == set(
        preview["files"]
    )
    assert not (path / ".venv").exists()
    for file in path.rglob("*.py"):
        compile(file.read_bytes(), str(file), "exec")
    assert "alembic" not in (path / "requirements.lock").read_text().lower()
    instructions = (path / "README.md").read_text(encoding="utf-8")
    assert "alembic upgrade head" in instructions
    assert "create-user --existing-schema" in instructions
    assert "app.manage init-db" not in instructions
    assert len(list((path / "migrations/versions").glob("*.py"))) == 2


def test_cycle_conflict_and_duplicate_exports(monkeypatch):
    registry = projects.manifests()
    monkeypatch.setattr(projects, "manifests", lambda: registry)
    db = registry["database"]
    db["requires"] = ["auth"]
    with pytest.raises(ValueError, match="Cyclic"):
        projects.resolve("django-crud", ["auth"])
    db["requires"] = []
    db["conflicts"] = ["auth"]
    with pytest.raises(ValueError, match="Incompatible"):
        projects.resolve("django-crud", ["auth"])
    db["conflicts"] = []
    db["files"] = ["README.md"]
    with pytest.raises(ValueError, match="Duplicate"):
        projects.assemble("django-crud", ["database"])
    db["files"] = ["../secrets"]
    with pytest.raises(ValueError, match="Unsafe"):
        projects.assemble("django-crud", ["database"])
    with pytest.raises(ValueError, match="Conflicting"):
        projects.pins([b"SQLAlchemy==2.0.0", b"sqlalchemy==2.0.1"])


def test_bootstrap_allowlist_skips_local_data(monkeypatch, tmp_path):
    from scripts import new_project

    source = tmp_path / "starters/fastapi-lite"
    source.mkdir(parents=True)
    (tmp_path / ".gitignore").write_text("config.local.json")
    (source / "README.md").write_text("Example")
    for name in ["config.local.json", "secret.pem", ".env", "private.txt", "test.db"]:
        (source / name).write_text("synthetic")
    data = tmp_path / "resources/level4"
    data.mkdir(parents=True)
    (data / "starters.json").write_text(json.dumps({"fastapi-lite": ["README.md"]}))
    monkeypatch.setattr(new_project, "ROOT", tmp_path)
    assert set(new_project.starter_files("fastapi-lite")) == {
        "README.md",
        ".gitignore",
        "AGENTS.md",
    }


def test_blocked_cli_does_not_write(tmp_path):
    import subprocess
    import sys

    command = [
        sys.executable,
        str(ROOT / "scripts/create_project.py"),
        "--starter",
        "django-crud",
        "--packs",
        "auth",
        "--destination",
        str(tmp_path / "demo"),
    ]
    preview = subprocess.run(command, cwd=tmp_path, check=True, text=True, capture_output=True)
    assert json.loads(preview.stdout)["packs"] == ["database", "auth"]
    assert not (tmp_path / "demo").exists()
    conflict = subprocess.run(
        [*command, "--preview", "--approved"], cwd=tmp_path, capture_output=True
    )
    assert conflict.returncode == 2 and not (tmp_path / "demo").exists()
    subprocess.run([*command, "--approved"], cwd=tmp_path, check=True, capture_output=True)
    generated = tmp_path / "demo"
    assert (generated / "records/dashboard.py").exists()
    assert (generated / "backup_sqlite.py").exists()
    assert not (generated / "app").exists()
    assert not (generated / ".env").exists()
    assert not (generated / ".venv").exists()
    retry = subprocess.run([*command, "--approved"], cwd=tmp_path, capture_output=True)
    assert retry.returncode == 2
