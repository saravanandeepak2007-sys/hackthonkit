"""Each phase runs in a different process against one temporary SQLite file."""
import os
import sys

os.environ["DJANGO_SETTINGS_MODULE"] = "django_fixture.settings"
import django
django.setup()

from django.core.management import call_command
from django.db import connections
from rest_framework.test import APIClient

client = APIClient()
phase = sys.argv[1]
if phase == "create":
    call_command("migrate", verbosity=0, interactive=False)
    call_command("check", verbosity=0)
    assert client.get("/tasks/").json() == []
    response = client.post("/tasks/", {"name": "persisted task"}, format="json")
    assert response.status_code == 201, response.content
    assert response.json() == {"id": 1, "name": "persisted task", "done": False}
    assert client.post("/tasks/", {"name": ""}, format="json").status_code == 400
    assert client.post("/tasks/", {}, format="json").status_code == 400
elif phase == "reopen-update":
    assert client.get("/tasks/1/").json()["name"] == "persisted task"
    assert len(client.get("/tasks/").json()) == 1
    response = client.put("/tasks/1/", {"name": "replacement", "done": False}, format="json")
    assert response.status_code == 200
    response = client.patch("/tasks/1/", {"done": True}, format="json")
    assert response.status_code == 200 and response.json()["done"] is True
elif phase == "reopen-delete":
    assert client.get("/tasks/1/").json() == {"id": 1, "name": "replacement", "done": True}
    response = client.delete("/tasks/1/")
    assert response.status_code == 204 and response.content == b""
    assert client.get("/tasks/1/").status_code == 404
    assert client.patch("/tasks/999/", {"done": True}, format="json").status_code == 404
elif phase == "reopen-empty":
    assert client.get("/tasks/").json() == []
    assert client.get("/tasks/1/").status_code == 404
else:
    raise ValueError(phase)
connections.close_all()
print(f"PASS Django phase: {phase}")
