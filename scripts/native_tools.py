"""Exercise installed native CLIs against disposable, loopback-only services."""

import json
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from native_env import copy_reviewed_inputs, native_env

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "starters/fastapi-lite"))

from app.db import Base, connect
from app.models import User
from app.security import password_hasher
from smoke import serve


def cli(package):
    folder = ROOT / "tools/node/node_modules" / package
    manifest = json.loads((folder / "package.json").read_text())
    entry = manifest["bin"]
    if isinstance(entry, dict):
        entry = next(iter(entry.values()))
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("Node.js is unavailable.")
    return [node, str(folder / entry)]


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def execute(command, cwd=ROOT, env=None):
    result = subprocess.run(
        command,
        cwd=cwd,
        env=native_env() if env is None else env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=120,
    )
    if result.returncode:
        # Child output is deliberately not exposed: native API tools can log auth headers.
        raise RuntimeError(
            "Native command failed: "
            + Path(command[1]).name
            + " (exit "
            + str(result.returncode)
            + ")"
        )
    return result


def routes(document):
    return {(row["method"].lower(), "/" + row["endpoint"]) for row in document["routes"]}


def verify_bruno(output):
    expected = {
        "health": 200,
        "list-items": 200,
        "create-item": 201,
        "get-item": 200,
        "update-item": 200,
        "unauthorized": 401,
        "invalid-item": 422,
        "forbidden": 403,
        "missing-item": 404,
        "delete-item": 204,
    }
    plain = re.sub(r"\x1b\[[0-9;]*m", "", output)
    rows = re.findall(r"^([\w-]+) \((\d{3})\b", plain, re.M)
    statuses = {name: int(status) for name, status in rows}
    check(len(rows) == len(expected) and statuses == expected, "Unexpected Bruno request results")
    check(re.search(r"\bTests\b[^\n\d]*10/10\b", plain), "Bruno did not pass all ten tests")
    # Save only the verified names and status codes, never child output or headers.
    lines = [f"{name} {code}" for name, code in statuses.items()]
    (ROOT / "reports/bruno.txt").write_text(
        "\n".join(lines + ["Tests 10/10", ""]), encoding="utf-8"
    )
    return statuses


def main():
    summary = {"timestamp": datetime.now(timezone.utc).isoformat(), "checks": []}
    report = ROOT / "reports/native.json"
    report.parent.mkdir(exist_ok=True)
    try:
        mockoon, bruno = cli("@mockoon/cli"), cli("@usebruno/cli")
        with tempfile.TemporaryDirectory(prefix="kit-native-") as directory:
            temporary = Path(directory)
            copy_reviewed_inputs(ROOT, temporary)
            tool_env = native_env()
            for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
                tool_env[key] = str(temporary)
            for name, command in [("mockoon", mockoon), ("bruno", bruno)]:
                result = execute(command + ["--version"], cwd=temporary, env=tool_env)
                summary[name + "_version"] = result.stdout.strip()
            imported = temporary / "import.json"
            execute(
                mockoon
                + [
                    "import",
                    "--input",
                    str(temporary / "mocks/openapi.json"),
                    "--output",
                    str(imported),
                    "--disable-external-refs",
                ],
                cwd=temporary,
                env=tool_env,
            )
            generated = json.loads(imported.read_text())
            saved = json.loads((temporary / "mocks/mockoon.json").read_text())
            check(routes(generated) == routes(saved), "Imported and saved Mockoon routes differ")
            summary["checks"].append("Native OpenAPI import and route comparison")
            execute(
                mockoon + ["validate", "--data", str(temporary / "mocks/mockoon.json")],
                cwd=temporary,
                env=tool_env,
            )
            summary["checks"].append("Native Mockoon schema validation")
            command = mockoon + [
                "start",
                "--data",
                str(temporary / "mocks/mockoon.json"),
                "--hostname",
                "127.0.0.1",
                "--port",
                "{port}",
                "--disable-log-to-file",
                "--disable-admin-api",
            ]
            with serve(command, temporary, tool_env) as client:
                fixtures = json.loads((ROOT / "mocks/scenarios.json").read_text())
                response = client.get("/health?scenario=unavailable")
                check(
                    response.status_code == 503
                    and response.json() == {"detail": "Database unavailable"},
                    "Mock health failure differs",
                )
                check(client.get("/api/v1/items").status_code == 200, "Mock GET failed")
                response = client.post("/api/v1/items", json={"title": "Synthetic demo task"})
                check(response.status_code == 201, "Mock POST failed")
                check(response.json()["title"] == "Synthetic demo task", "Mock POST shape failed")
                example = fixtures["success"]["body"][0]
                for method in ("GET", "PUT"):
                    response = client.request(
                        method,
                        "/api/v1/items/1",
                        json={"title": example["title"]} if method == "PUT" else None,
                    )
                    check(
                        response.status_code == 200 and response.json() == example,
                        "Mock item response differs",
                    )
                response = client.delete("/api/v1/items/1")
                check(response.status_code == 204 and not response.content, "Mock DELETE failed")
                summary["mock_scenarios"] = {"unavailable": 503}
                for name, fixture in fixtures.items():
                    response = client.get("/api/v1/items", params={"scenario": name})
                    check(
                        response.status_code == fixture["status"], "Mock scenario failed: " + name
                    )
                    check(response.json() == fixture["body"], "Mock scenario body differs: " + name)
                    for header, value in fixture.get("headers", {}).items():
                        check(response.headers[header] == value, "Mock response header differs")
                    summary["mock_scenarios"][name] = response.status_code
                summary["checks"].append(
                    "Native Mockoon all six operations, seven item scenarios and health failure"
                )

            env = tool_env.copy()
            server_env = native_env()
            server_env["KIT_DATABASE_URL"] = (
                "sqlite:///" + (temporary / "fastapi.sqlite3").as_posix()
            )
            env["KIT_DEMO_USERNAME"] = "synthetic-writer"
            env["KIT_READONLY_USERNAME"] = "synthetic-reader"
            password = secrets.token_urlsafe(24)
            env["KIT_DEMO_PASSWORD"] = password
            engine, sessions = connect(server_env["KIT_DATABASE_URL"])
            try:
                Base.metadata.create_all(engine)
                with sessions() as db:
                    for name, can_write in [
                        (env["KIT_DEMO_USERNAME"], True),
                        (env["KIT_READONLY_USERNAME"], False),
                    ]:
                        db.add(
                            User(
                                username=name,
                                password_hash=password_hasher.hash(password),
                                can_write=can_write,
                            )
                        )
                    db.commit()
            finally:
                engine.dispose()
            backend = [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "{port}",
            ]
            with serve(backend, ROOT / "starters/fastapi-lite", server_env) as client:
                command = bruno + [
                    "run",
                    "--env",
                    "ci",
                    "--env-var",
                    "baseUrl=" + str(client.base_url).rstrip("/"),
                ]
                result = execute(command, cwd=temporary / "bruno", env=env)
                summary["bruno_statuses"] = verify_bruno(result.stdout)
                summary["checks"].append(
                    "Native Bruno collection against FastAPI: CRUD, 401, 403, 404 and 422"
                )
                # Native collection deletes its created item; verify cleanup on the server.
                response = client.get("/api/v1/items", auth=(env["KIT_DEMO_USERNAME"], password))
                check(
                    response.status_code == 200 and response.json() == [],
                    "Bruno CRUD cleanup failed",
                )
        summary["status"] = "passed"
        return 0
    except Exception as error:
        summary["status"] = "failed"
        summary["error"] = str(error)
        print(str(error))
        return 1
    finally:
        report.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("Native tool verification:", summary.get("status", "incomplete"))


if __name__ == "__main__":
    sys.exit(main())
