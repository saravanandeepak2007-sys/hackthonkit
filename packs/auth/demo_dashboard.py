"""Disposable Django demo. No user-specified database path or reset operation."""

import argparse
import os
import secrets
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import django
from backup_sqlite import backup


def smoke(passwords, database):
    from django.test import Client

    sessions = []
    url = "/dashboard/api/items/"
    for name, password in passwords.items():
        client = Client(enforce_csrf_checks=True)
        login = "/dashboard/login/"
        client.get(login)
        result = client.post(
            login,
            {
                "username": name,
                "password": password,
                "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
            },
        )
        if result.status_code != 302:
            raise RuntimeError("Login failed")
        rows = client.get(url).json()
        if [row["title"] for row in rows] != [f"Checklist for {name}"]:
            raise RuntimeError("Unexpected demo rows")
        sessions.append((client, rows[0]["id"]))
    for current, other in ((0, 1), (1, 0)):
        if sessions[current][0].get(url + str(sessions[other][1]) + "/").status_code != 404:
            raise RuntimeError("Cross-owner read failed")
    snapshot = backup(database, database.with_name("snapshot.sqlite3"), profile="django")
    restored = backup(snapshot, database.with_name("restored.sqlite3"), profile="django")
    with closing(sqlite3.connect(restored.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT count(*) FROM records_item").fetchone() != (2,) or db.execute(
            "SELECT count(*) FROM django_session"
        ).fetchone() != (0,):
            raise RuntimeError("Recovery check failed")
    print("PASS synthetic accounts, CSRF login, owner isolation, backup and clean restoration")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--serve", action="store_true", help="Prompt for separate passwords and serve on loopback"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="dashboard-demo-") as folder:
        database = Path(folder).resolve() / "demo.sqlite3"
        os.environ.update(
            DJANGO_SETTINGS_MODULE="config.settings",
            DJANGO_DB_PATH=str(database),
            DJANGO_SECRET_KEY=secrets.token_urlsafe(64),
            PYTHON_DOTENV_DISABLED="1",
        )
        django.setup()
        from django.core.management import call_command
        from django.db import connections
        from records.management.commands.create_dashboard_user import provision
        from records.models import Item

        settings = connections["default"].settings_dict
        if (
            settings["ENGINE"] != "django.db.backends.sqlite3"
            or Path(settings["NAME"]) != database
            or database.exists()
        ):
            raise RuntimeError("Demo requires a fresh private SQLite file")
        try:
            call_command("migrate", interactive=False, verbosity=0)
            passwords = {}
            for name in ("alice", "bob"):
                if args.serve:
                    print(f"Set a temporary password for {name}")
                    call_command("create_dashboard_user", name)
                    from django.contrib.auth import get_user_model

                    user = get_user_model().objects.get(username=name)
                else:
                    passwords[name] = secrets.token_urlsafe(32)
                    user = provision(name, passwords[name])
                Item.objects.create(owner=user, title=f"Checklist for {name}")
            if args.serve:
                print(
                    "Open http://127.0.0.1:8001/dashboard/ in two browser profiles. Stop with Ctrl+C."
                )
                call_command("runserver", "127.0.0.1:8001", use_reloader=False, use_threading=False)
            else:
                smoke(passwords, database)
        finally:
            connections.close_all()


if __name__ == "__main__":
    main()
