"""Run only disposable exports with their matching starter interpreters."""

import json
import os
import secrets
import subprocess
import sys

import pytest
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate

from scripts.create_project import ROOT, generate
from scripts.smoke import serve

DJANGO = (
    ROOT
    / "starters/django-crud/.venv"
    / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
)
DASH = "/dashboard/"
ITEMS = DASH + "api/items/"


def environment(tmp_path):
    env = os.environ.copy()
    for key in list(env):
        if key.startswith(("KIT_", "DJANGO_", "PYTHONPATH")):
            del env[key]
    return dict(
        env,
        DJANGO_SECRET_KEY=secrets.token_urlsafe(64),
        DJANGO_DB_PATH=str(tmp_path / "demo.sqlite3"),
        KIT_DATABASE_URL="sqlite:///" + (tmp_path / "demo.sqlite3").as_posix(),
    )


def execute(project, env, *args):
    subprocess.run([str(arg) for arg in args], cwd=project, env=env, check=True, timeout=90)


def test_generated_fastapi(tmp_path):
    project = tmp_path / "standalone"
    result = generate("fastapi-lite", ["database", "foundation"], project, approved=True)
    assert result["created"]
    assert not (project / "records").exists()
    env = environment(tmp_path)
    execute(project, env, sys.executable, "-m", "pytest", "-q", "tests", "test_recovery.py")
    with serve(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.foundation:app",
            "--host",
            "127.0.0.1",
            "--port",
            "{port}",
        ],
        project,
        env,
    ) as client:
        readiness = json.loads((project / "contracts/ready.json").read_text())
        assert client.get(readiness["path"]).json() == readiness["responses"]["200"]
        schema = client.get("/openapi.json").json()
        validate(schema)
        starter = json.loads((project / "contracts/starter.json").read_text())
        assert set(schema["paths"]) == set(starter["paths"]) | {"/ready"}
        for path, spec in starter["paths"].items():
            assert schema["paths"][path] == spec


def test_generated_django(tmp_path):
    project = tmp_path / "standalone"
    result = generate("django-crud", ["auth"], project, approved=True)
    assert result["packs"] == ["database", "auth"]
    assert not (project / "app").exists()
    env = environment(tmp_path)
    execute(project, env, DJANGO, "manage.py", "test")
    execute(project, env, DJANGO, "manage.py", "migrate", "--noinput")
    env["DEMO_TEST_PASSWORD"] = secrets.token_urlsafe(24)
    execute(
        project,
        env,
        DJANGO,
        "manage.py",
        "shell",
        "-c",
        "import os; from unittest.mock import patch; from django.core.management import call_command\n"
        "with patch('records.management.commands.create_dashboard_user.getpass',return_value=os.environ['DEMO_TEST_PASSWORD']):\n"
        "    for name in ('alice','bob'): call_command('create_dashboard_user',name)",
    )
    password = env.pop("DEMO_TEST_PASSWORD")
    contract = json.loads((project / "contracts/dashboard.json").read_text())
    validate(contract)
    api = contract["paths"][ITEMS]
    command = [str(DJANGO), "manage.py", "runserver", "127.0.0.1:{port}", "--noreload"]

    def login(client, name):
        client.cookies.clear()
        assert client.get(DASH + "login/").status_code == 200
        response = client.post(
            DASH + "login/",
            data={
                "username": name,
                "password": password,
                "csrfmiddlewaretoken": client.cookies["csrftoken"],
            },
        )
        assert response.status_code == 302
        assert client.get(DASH + "api/me/").json() == {"username": name}
        return {"X-CSRFToken": client.cookies["csrftoken"]}

    with serve(command, project, env) as client:
        headers = login(client, "alice")
        response = client.post(
            ITEMS, json={"title": "Keep me", "completed": False}, headers=headers
        )
        assert response.status_code == 201
        original = response.json()
        Draft202012Validator(
            api["post"]["responses"]["201"]["content"]["application/json"]["schema"]
        ).validate(original)
        url = ITEMS + str(original["id"]) + "/"
        alice_cookies = dict(client.cookies)
        login(client, "bob")
        assert client.get(url).status_code == 404
    backup = tmp_path / "copy.sqlite3"
    restored = tmp_path / "restored.sqlite3"
    for source, target in [(env["DJANGO_DB_PATH"], backup), (backup, restored)]:
        execute(
            project, env, DJANGO, "backup_sqlite.py", "--source", source, "--destination", target
        )
    # Creating the snapshot must not revoke sessions on the live database.
    with serve(command, project, env) as client:
        client.cookies.update(alice_cookies)
        assert client.get(url).json() == original
        assert client.post(DASH + "logout/", headers=headers).status_code == 302
        client.cookies.clear()
        client.cookies.update(alice_cookies)
        assert client.get(url).status_code == 401
    env["DJANGO_DB_PATH"] = str(restored)
    with serve(command, project, env) as client:
        client.cookies.update(alice_cookies)
        assert client.get(url).status_code == 401
        login(client, "bob")
        assert client.get(ITEMS).json() == []
        headers = login(client, "alice")
        assert client.get(ITEMS).json() == [original]
        assert client.put(
            url, json={"title": "Recovered", "completed": True}, headers=headers
        ).json()["completed"]
        assert client.delete(url, headers=headers).status_code == 204
    env["DJANGO_DB_PATH"] = str(tmp_path / "demo.sqlite3")
    with serve(command, project, env) as client:
        login(client, "alice")
        assert client.get(url).json() == original


@pytest.mark.parametrize("starter", ["fastapi-lite", "django-crud"])
def test_preview_and_reject_overwrite(tmp_path, starter):
    path = tmp_path / "target"
    plan = generate(starter, [], path)
    assert not path.exists() and not plan["created"]
    assert ".env.example" in plan["files"]
    assert not set(plan["files"]).intersection({".env", "config.local.json", "demo.sqlite3"})
    path.mkdir()
    with pytest.raises(FileExistsError):
        generate(starter, [], path, approved=True)
    assert not list(path.iterdir())
