"""Real subprocess restart and loopback HTTP checks using disposable data only."""

import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "starters/fastapi-lite"))
from app.db import Base, connect
from app.models import User
from app.security import password_hasher


@contextmanager
def serve(command, cwd, env):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    command = [part.replace("{port}", str(port)) for part in command]
    with tempfile.TemporaryFile(mode="w+b") as log:
        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdout=log,
            stderr=log,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        try:
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=2
            ) as client:
                for _ in range(100):
                    if process.poll() is not None:
                        raise RuntimeError(
                            f"Local server exited before health check ({process.returncode})"
                        )
                    try:
                        if client.get("/health").status_code == 200:
                            break
                    except httpx.HTTPError:
                        pass
                    time.sleep(0.1)
                else:
                    raise RuntimeError("Server health timeout")
                yield client
        finally:
            if process.poll() is None:
                if os.name == "nt":
                    # The venv launcher can exit before its interpreter releases SQLite.
                    # Stop only this test-owned process tree before removing test data.
                    subprocess.run(
                        [
                            str(Path(os.environ["SystemRoot"]) / "System32/taskkill.exe"),
                            "/PID",
                            str(process.pid),
                            "/T",
                            "/F",
                        ],
                        check=True,
                        capture_output=True,
                        timeout=10,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                else:
                    process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


def main():
    with tempfile.TemporaryDirectory(prefix="kit-smoke-") as directory:
        folder = Path(directory)
        env = dict(os.environ)
        env["KIT_DATABASE_URL"] = "sqlite:///" + (folder / "fastapi.sqlite3").as_posix()
        engine, sessions = connect(env["KIT_DATABASE_URL"])
        Base.metadata.create_all(engine)
        password = secrets.token_urlsafe(24)
        with sessions() as db:
            db.add(User(username="synthetic", password_hash=password_hasher.hash(password)))
            db.commit()
        engine.dispose()
        command = [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "{port}",
        ]
        cwd = ROOT / "starters/fastapi-lite"
        with serve(command, cwd, env) as client:
            response = client.post(
                "/api/v1/items",
                json={"title": "Survives process restart"},
                auth=("synthetic", password),
            )
            if response.status_code != 201:
                raise RuntimeError("Create request failed")
            item_id = response.json()["id"]
        with serve(command, cwd, env) as client:
            response = client.get(f"/api/v1/items/{item_id}", auth=("synthetic", password))
            if (
                response.status_code != 200
                or response.json()["title"] != "Survives process restart"
            ):
                raise RuntimeError("Restart persistence failed")
        print("PASS: FastAPI process startup, HTTP CRUD and persistence after stop/restart")
        django = ROOT / "starters/django-crud"
        executable = django / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        env["DJANGO_SECRET_KEY"] = secrets.token_urlsafe(64)
        env["DJANGO_DB_PATH"] = str(folder / "django.sqlite3")
        subprocess.run(
            [str(executable), "manage.py", "migrate", "--noinput"],
            cwd=django,
            env=env,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with serve(
            [
                str(executable),
                "manage.py",
                "runserver",
                "127.0.0.1:{port}",
                "--noreload",
                "--insecure",
            ],
            django,
            env,
        ) as client:
            if client.get("/api/v1/items").status_code != 401:
                raise RuntimeError("Authentication guard failed")
        print("PASS: Django migrations, process startup, HTTP health and authentication guard")


if __name__ == "__main__":
    main()
