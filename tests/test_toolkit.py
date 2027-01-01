import json
import sys
import threading
from pathlib import Path

import httpx
import pytest
import yaml
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "starters" / "fastapi-lite"))
sys.path.insert(0, str(ROOT))
from app.main import app

from mocks.server import SCENARIOS, Handler, ThreadingHTTPServer
from scripts.new_project import create


def test_required_files_and_skill_metadata():
    for folder in [
        ".agents/skills",
        ".codex",
        "starters/fastapi-lite",
        "starters/django-crud",
        "integrations",
        "api",
        "mocks",
        "bruno",
        "tests",
        "scripts",
        "docs",
    ]:
        assert (ROOT / folder).is_dir(), folder
    for file in ["AGENTS.md", "README.md", ".gitignore", "api/openapi.json"]:
        assert (ROOT / file).is_file(), file
    skills = list((ROOT / ".agents/skills").glob("*/SKILL.md"))
    assert len(skills) == 4
    for skill in skills:
        text = skill.read_text(encoding="utf-8")
        metadata = yaml.safe_load(text.split("---", 2)[1])
        assert metadata["name"] == skill.parent.name
        assert isinstance(metadata["description"], str) and metadata["description"].strip()
        assert len(text.split("---", 2)[2].strip()) > 100


def test_contract_and_examples():
    contract = json.loads((ROOT / "api/openapi.json").read_text())
    validate(contract)
    validate(json.loads((ROOT / "mocks/openapi.json").read_text()))
    assert contract == app.openapi(), "Contract drift: review API changes before explicit export"
    schema = contract["components"]["schemas"]["ItemOutput"]
    Draft202012Validator(schema).validate(SCENARIOS["success"]["body"][0])
    for name in ["unauthorized", "forbidden", "missing", "server-error"]:
        Draft202012Validator(contract["components"]["schemas"]["Error"]).validate(
            SCENARIOS[name]["body"]
        )
    assert contract["paths"]["/api/v1/items"]["get"]["security"] == [{"HTTPBasic": []}]


@pytest.fixture()
def mock_url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://127.0.0.1:" + str(server.server_port)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_mock_scenarios_over_http(mock_url):
    with httpx.Client(base_url=mock_url, trust_env=False) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/health?scenario=unavailable").status_code == 503
        assert client.post("/health").status_code == 405
        assert client.delete("/api/v1/items").status_code == 405
        assert client.post("/api/v1/items/1").status_code == 405
        assert client.put("/api/v1/items/1", json={"title": "Updated"}).status_code == 200
        response = client.options("/api/v1/items", headers={"Origin": "http://localhost:5173"})
        assert response.status_code == 204
        assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
        response = client.options("/api/v1/items", headers={"Origin": "https://untrusted.invalid"})
        assert response.status_code == 403
        assert "access-control-allow-origin" not in response.headers
        for name, fixture in SCENARIOS.items():
            response = client.get("/api/v1/items", params={"scenario": name})
            assert response.status_code == fixture["status"]
            assert response.json() == fixture["body"]
        assert client.post("/api/v1/items", json={"title": "Example"}).status_code == 201
        assert client.post("/api/v1/items", json={"title": ""}).status_code == 422
        assert client.post("/api/v1/items", json={"title": " " * 5}).status_code == 422
        assert client.post("/api/v1/items", json={"title": " " + "a" * 120}).status_code == 422
        assert client.post("/api/v1/items", json={"title": " x "}).json()["title"] == "x"
        assert client.delete("/api/v1/items/1").status_code == 204
        assert client.get("/missing").status_code == 404


@pytest.mark.parametrize("starter", ["fastapi-lite", "django-crud"])
def test_clean_bootstrap(tmp_path, starter):
    target = create(starter, tmp_path / starter)
    assert (target / ".env.example").is_file()
    assert (target / "requirements.lock").is_file()
    assert not (target / ".venv").exists()
    assert not (target / ".env").exists()
    assert not list(target.rglob("*.sqlite3"))
    with pytest.raises(FileExistsError):
        create(starter, target)
