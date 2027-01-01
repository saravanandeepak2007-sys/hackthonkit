import json
import re
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def test_mock_and_bruno_routes_match_backend():
    real = json.loads((ROOT / "api/openapi.json").read_text())
    mock = json.loads((ROOT / "mocks/openapi.json").read_text())
    methods = {"get", "post", "put", "delete", "patch"}
    expected = {
        (method, path)
        for path, routes in real["paths"].items()
        for method in routes
        if method in methods
    }
    actual = {
        (method, path)
        for path, routes in mock["paths"].items()
        for method in routes
        if method in methods
    }
    assert expected == actual
    covered = set()
    for file in (ROOT / "bruno").glob("*.bru"):
        source = file.read_text()
        method = re.search(r"^(get|post|put|delete|patch)\s*{", source, re.M).group(1)
        path = re.search(r"url: {{baseUrl}}([^\n]+)", source).group(1).strip()
        path = re.sub(r"/(?:{{itemId}}|\d+)$", "/{item_id}", path)
        assert (method, path) in expected, file.name
        covered.add((method, path))
        operation = real["paths"][path][method]
        if operation.get("security") and file.stem != "unauthorized":
            assert "auth: basic" in source
            assert re.findall(r"password:\s*(\S+)", source) == ["{{process.env.KIT_DEMO_PASSWORD}}"]
            username = "KIT_READONLY_USERNAME" if file.stem == "forbidden" else "KIT_DEMO_USERNAME"
            assert re.findall(r"username:\s*(\S+)", source) == ["{{process.env." + username + "}}"]
        else:
            assert "auth: none" in source and "auth:basic" not in source
        if "requestBody" in operation:
            body = json.loads(re.search(r"body:json \{(.*?)\n\}", source, re.S).group(1))
            schema = operation["requestBody"]["content"]["application/json"]["schema"]
            validator = Draft202012Validator(dict(schema, components=real["components"]))
            assert validator.is_valid(body) == (file.stem != "invalid-item")
    assert covered == expected
    assert mock["components"]["schemas"] == real["components"]["schemas"]


def test_native_responses_match_contract():
    real = json.loads((ROOT / "api/openapi.json").read_text())
    mock = json.loads((ROOT / "mocks/openapi.json").read_text())
    native = json.loads((ROOT / "mocks/mockoon.json").read_text())
    assert native["hostname"] == "127.0.0.1" and not native["proxyMode"]
    seen = set()
    for route in native["routes"]:
        path = "/" + re.sub(r":(\w+)", r"{\1}", route["endpoint"])
        method = route["method"]
        seen.add((path, method))
        contract = real["paths"][path][method]["responses"]
        imported = mock["paths"][path][method]["responses"]
        assert set(contract) <= set(imported)
        assert {str(row["statusCode"]) for row in route["responses"]} == set(imported)
        for row in route["responses"]:
            assert row["disableTemplating"] and row["bodyType"] == "INLINE"
            code = str(row["statusCode"])
            if code == "204":
                assert row["body"] == ""
                continue
            media = imported[code]["content"]["application/json"]
            if code in contract:
                assert media["schema"] == contract[code]["content"]["application/json"]["schema"]
            else:
                assert code == "429" and media["schema"] == {"$ref": "#/components/schemas/Error"}
            body = json.loads(row["body"])
            assert body == media["example"]
            Draft202012Validator(dict(media["schema"], components=real["components"])).validate(
                body
            )
    assert seen == {(p, m) for p, methods in real["paths"].items() for m in methods}


def test_workflow_structure_and_pins():
    # BaseLoader keeps GitHub's YAML 'on' as a string, instead of a YAML 1.1 boolean.
    workflow = yaml.load(
        (ROOT / ".github/workflows/backend-quality.yml").read_text(), Loader=yaml.BaseLoader
    )
    assert {"push", "pull_request"} <= set(workflow["on"])
    for trigger in ("push", "pull_request"):
        assert {"resources/**", "packs/**", "contracts/**", "examples/**", "rehearsals/**"} <= set(
            workflow["on"][trigger]["paths"]
        )
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["quality"]
    assert job["runs-on"] == "ubuntu-latest"
    assert 1 <= int(job["timeout-minutes"]) <= 30
    commands = []
    for step in job["steps"]:
        assert "continue-on-error" not in step
        if "uses" in step:
            assert re.fullmatch(
                r"actions/(checkout|setup-python|setup-node)@[0-9a-f]{40}", step["uses"]
            )
        if "run" in step:
            commands.append(step["run"])
    assert "python scripts/verify_level4.py --preflight-only" in commands
    assert any("quality.py" in command for command in commands)
    assert any("verify.py" in command for command in commands)
    assert any("run_native.py" in command for command in commands)
    checkout = job["steps"][0]
    assert checkout["with"]["persist-credentials"] == "false"
