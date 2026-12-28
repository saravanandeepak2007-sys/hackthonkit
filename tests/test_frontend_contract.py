"""Contract-based frontend boundary tests; no Stitch frontend is fabricated."""

import json
import re
import secrets
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "starters/fastapi-lite"))
from app.core import Settings
from app.main import create_app
from app.models import User
from app.security import password_hasher

CONTRACT = json.loads((ROOT / "api/openapi.json").read_text())


@pytest.fixture()
def browser_api(tmp_path):
    app = create_app(
        Settings(
            database_url="sqlite:///" + (tmp_path / "browser.sqlite3").as_posix(),
            cors_origins=["http://localhost:5173"],
            _env_file=None,
        )
    )
    password = secrets.token_urlsafe(24)
    config = (ROOT / "bruno/environments/ci.bru").read_text()
    base_url = re.search(r"baseUrl:\s*(\S+)", config).group(1)
    assert base_url == "http://127.0.0.1:8000"
    with TestClient(app, base_url=base_url) as client:
        with app.state.sessions() as db:
            for username, writable in [("writer", True), ("reader", False)]:
                db.add(
                    User(
                        username=username,
                        password_hash=password_hasher.hash(password),
                        can_write=writable,
                    )
                )
            db.commit()
        yield client, password


def validate_response(path, method, response):
    schema = CONTRACT["paths"][path][method]["responses"][str(response.status_code)]["content"][
        "application/json"
    ]["schema"]
    # Resolve local schema references against the complete contract.
    wrapper = dict(schema, components=CONTRACT["components"])
    Draft202012Validator(wrapper).validate(response.json())


def test_json_workflow_matches_contract(browser_api):
    client, password = browser_api
    client.auth = ("writer", password)
    body = {"title": "Frontend contract example", "completed": False}
    schema = CONTRACT["paths"]["/api/v1/items"]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]
    Draft202012Validator(dict(schema, components=CONTRACT["components"])).validate(body)
    created = client.post("/api/v1/items", json=body)
    assert created.status_code == 201
    validate_response("/api/v1/items", "post", created)
    result = client.get("/api/v1/items")
    assert result.status_code == 200
    validate_response("/api/v1/items", "get", result)
    assert result.json()[0]["title"] == "Frontend contract example"
    url = "/api/v1/items/" + str(created.json()["id"])
    updated = client.put(url, json={**body, "completed": True})
    assert updated.status_code == 200 and updated.json()["completed"] is True
    validate_response("/api/v1/items/{item_id}", "put", updated)
    deleted = client.delete(url)
    assert deleted.status_code == 204 and deleted.content == b""


@pytest.mark.parametrize(
    "scenario,expected",
    [
        ("anonymous", 401),
        ("wrong-password", 401),
        ("reader", 403),
        ("invalid-title", 422),
        ("invalid-json", 422),
    ],
)
def test_frontend_errors(browser_api, scenario, expected):
    client, password = browser_api
    auth = (
        None
        if scenario == "anonymous"
        else (
            "reader" if scenario == "reader" else "writer",
            "incorrect" if scenario == "wrong-password" else password,
        )
    )
    if scenario == "invalid-json":
        response = client.post(
            "/api/v1/items", auth=auth, content=b"{", headers={"Content-Type": "application/json"}
        )
    else:
        body = {"title": ""} if scenario == "invalid-title" else {"title": "Synthetic"}
        response = client.post("/api/v1/items", auth=auth, json=body)
    assert response.status_code == expected
    validate_response("/api/v1/items", "post", response)
    assert "password" not in response.text.lower() and password not in response.text


def test_cors_preflight_and_auth_boundary(browser_api):
    client, _ = browser_api
    headers = {
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    response = client.options("/api/v1/items", headers=headers)
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == headers["Origin"]
    denied = client.get("/api/v1/items", headers={"Origin": headers["Origin"]})
    assert denied.status_code == 401
    assert denied.headers["WWW-Authenticate"] == "Basic"
    assert denied.headers["access-control-allow-origin"] == headers["Origin"]
    headers["Origin"] = "https://untrusted.invalid"
    response = client.options("/api/v1/items", headers=headers)
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
