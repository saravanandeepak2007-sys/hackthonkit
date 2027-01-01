import json
import re
from datetime import date

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from integrations.level3 import activate
from integrations.level3.selector import DATA, load, select

CASES = {
    "ai": {"fastapi", "local-auth", "sqlite", "ollama"},
    "management": {"django", "local-auth", "sqlite", "polling"},
    "iot": {"fastapi", "local-auth", "sqlite", "mqtt", "mosquitto", "twin", "polling"},
    "twin": {"fastapi", "local-auth", "sqlite", "twin", "openusd", "sse"},
}


@pytest.mark.parametrize("case", CASES)
def test_selection_acceptance(case):
    req = load(f"cases/{case}.json")
    result = select(req)
    assert not result["blockers"]
    assert result["requires_architecture_approval"] and not result["implementation_authorized"]
    assert set(result["recommendation"]) == CASES[case]
    assert {"redis", "postgres", "microservices"} <= result["excluded"].keys()
    assert ("mqtt" in result["excluded"]) == (case != "iot")
    assert any("INR 0" in r for r in result["risks"])
    assert any("Hardware" in r for r in result["risks"])
    feasible = [o for o in result["options"] if o["within_time"]]
    assert len({tuple(o["resources"]) for o in feasible}) >= 2
    assert result["recommendation"] == feasible[0]["resources"]
    assert feasible[0]["estimated_minutes"] == min(o["estimated_minutes"] for o in feasible)
    for opt in feasible:
        ids = set(opt["resources"])
        assert not ids.intersection(result["excluded"])
        assert len(ids & {"fastapi", "django"}) == 1 and len(ids & {"sqlite", "postgres"}) == 1
        assert set(opt["fallbacks"]) == ids == set(opt["reasons"])
        assert all(opt["fallbacks"].values()) and opt["tradeoff"]
        assert 0 < opt["estimated_minutes"] <= 360
        if case == "management":
            assert "django" in ids
        if case == "twin":
            assert ids & {"websocket", "sse"} and "polling" not in ids


@pytest.mark.parametrize(
    ("case", "change", "keyword"),
    [
        ("ai", {"model_fit_verified": False}, "model"),
        ("ai", {"free_disk_gb": 1}, "hardware"),
        (
            "ai",
            {
                "auth": "managed",
                "connectivity": "internet",
                "ready": ["identity", "load-test"],
                "users": 3,
                "monthly_active_users": 50001,
            },
            "allowance",
        ),
        ("iot", {"ready": []}, "broker"),
        ("twin", {"ready": []}, "scene"),
        ("management", {"hours": 1}, "options"),
        ("management", {"users": 100}, "load"),
        ("ai", {"deployment": "hosted"}, "host"),
        ("management", {"external_api": "required", "ready": ["api"]}, "offline"),
        ("management", {"writes": "concurrent"}, "postgres"),
        ("ai", {"auth": "managed"}, "identity"),
        ("ai", {"deployment": "lan", "connectivity": "lan"}, "TLS"),
    ],
)
def test_selection_stops(case, change, keyword):
    result = select({**load(f"cases/{case}.json"), **change})
    assert result["recommendation"] is None
    assert keyword in " ".join(result["blockers"])
    assert result["requires_architecture_approval"] and not result["implementation_authorized"]


def test_requirements_drive_selection_independently_of_category():
    req = load("cases/iot.json")
    result = select({**req, "features": ["ingest"], "ready": []})
    assert "mqtt" not in result["recommendation"] and "mosquitto" not in result["recommendation"]
    result = select({**req, "features": ["read"], "writes": "concurrent", "ready": ["postgres"]})
    assert "postgres" in result["recommendation"] and "sqlite" not in result["recommendation"]
    result = select({**req, "updates": "duplex"})
    assert result["blockers"] and all("websocket" in o["resources"] for o in result["options"])


@pytest.mark.parametrize(
    "invalid",
    [
        {"budget_inr": 1},
        {"hours": 7},
        {"users": 0},
        {"features": ["invented"]},
        {"token": "placeholder"},
    ],
)
def test_invalid_briefs(invalid):
    with pytest.raises(ValueError):
        select({**load("cases/ai.json"), **invalid})


def test_catalog_and_examples():
    for name in ["requirements", "catalog", "state"]:
        Draft202012Validator.check_schema(load(name + ".schema.json"))
    catalog = load("catalog.json")
    Draft202012Validator(load("catalog.schema.json"), format_checker=FormatChecker()).validate(
        catalog
    )
    resources = catalog["resources"]
    markdown = (activate.ROOT / "docs/LEVEL3_RESOURCE_CATALOG.md").read_text(encoding="utf-8")
    inventory = re.findall(r"^\| \[.*?\]\(.*?\) `([a-z0-9-]+)`", markdown, re.M)
    assert len(inventory) == len(resources) == 20
    assert set(inventory) == set(resources)
    assert set(activate.PROFILES) == set(load("config.example.json")) <= resources.keys()
    for key, row in resources.items():
        assert date.fromisoformat(row["last_verified"]) <= date.today()
        assert all(url.startswith("https://") for url in row["sources"])
        if key in {"appwrite", "managed-auth", "supabase"}:
            assert any("pricing" in url for url in row["sources"])
            assert row["status"] not in {"installed", "tested"}
    assert "unverified" in resources["appwrite"]["plan"]
    assert "50,000" in resources["supabase"]["plan"]
    assert {"ai", "management", "iot", "twin"} == {p.stem for p in (DATA / "cases").glob("*.json")}


def test_lock_consistency():
    combined = activate.plan(activate.PROFILES)
    assert len(combined["pins"]) == len((DATA / "wheels.lock").read_text().splitlines())
    versions = {}
    for pin in combined["pins"]:
        name, version = pin.split()[0].split("==")
        versions[name] = version
    for folder in ["starters/fastapi-lite", "starters/django-crud", "tools/quality"]:
        for line in (activate.ROOT / folder / "requirements.lock").read_text().splitlines():
            name, version = line.split("==")
            key = name.lower().replace("_", "-")
            if key in versions:
                assert versions[key] == version
    assert activate.plan(["twin"])["pins"] == []
    assert len(activate.plan(["mqtt"])["pins"]) == 1
    assert (
        activate.plan(["httpx", "supabase", "ollama"])["pins"] == activate.plan(["httpx"])["pins"]
    )


@pytest.mark.parametrize("profile", activate.PROFILES)
def test_isolated_export(profile, tmp_path):
    dest = tmp_path / "adapter"
    plan = activate.plan([profile])
    assert not dest.exists()
    with pytest.raises(PermissionError):
        activate.export([profile], dest)
    assert not dest.exists()
    assert activate.export([profile], dest, approved=True) == plan
    assert set(json.loads((dest / "config.example.json").read_text())) == {profile}
    assert (dest / "requirements.lock").read_text().splitlines() == plan["pins"]
    assert not (dest / ".venv").exists()
    assert {p.stem for p in dest.glob("*.py")} == set(plan["modules"])
    for p in dest.glob("*.py"):
        assert all(
            (dest / (dep + ".py")).is_file()
            for dep in re.findall(r"^from \.(\w+) import", p.read_text(), re.M)
        )
    assert (dest / "state.schema.json").is_file() == ("twin" in plan["modules"])
    with pytest.raises(FileExistsError):
        activate.export([profile], dest, approved=True)


def test_unsafe_export_rejected():
    for item in ["../", "all", "unknown"]:
        with pytest.raises(ValueError):
            activate.plan([item])
    with pytest.raises(ValueError):
        activate.export(["mqtt"], activate.ROOT / "starters", approved=True)
