"""Build a complete mock import contract without changing the backend contract."""

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build():
    contract = json.loads((ROOT / "api/openapi.json").read_text())
    mock = copy.deepcopy(contract)
    mock["openapi"] = "3.0.3"
    mock["info"] = {"title": "Synthetic backend mocks", "version": "1.0.0"}
    mock["servers"] = [{"url": "http://127.0.0.1:4010"}]
    mock["x-mock-only"] = "Stateless scenarios; auth and rate limiting are simulated."
    scenarios = json.loads((ROOT / "mocks/scenarios.json").read_text())
    item = scenarios["success"]["body"][0]
    for path, methods in mock["paths"].items():
        for method, operation in methods.items():
            responses = operation["responses"]
            operation.setdefault("parameters", []).append(
                {
                    "in": "query",
                    "name": "scenario",
                    "required": False,
                    "schema": {
                        "type": "string",
                        "enum": ["unavailable"] if path == "/health" else list(scenarios),
                    },
                    "description": "Mock-only failure simulation; remove for the real API.",
                }
            )
            if path == "/health":
                responses["200"]["content"]["application/json"]["example"] = {"status": "ok"}
                responses["503"]["content"]["application/json"]["example"] = {
                    "detail": "Database unavailable"
                }
                continue
            for code, response in responses.items():
                if code == "204":
                    continue
                body = item if code in ("200", "201") else {"detail": "Synthetic error"}
                if method == "get" and path.endswith("items") and code == "200":
                    body = [item]
                if code == "422":
                    body = scenarios["validation"]["body"]
                response.setdefault("content", {}).setdefault("application/json", {})["example"] = (
                    body
                )
            for name, fixture in scenarios.items():
                if name == "success":
                    continue
                code = str(fixture["status"])
                response = responses.setdefault(code, {"description": name})
                media = response.setdefault("content", {}).setdefault("application/json", {})
                media["example"] = fixture["body"]
                schema = "HTTPValidationError" if code == "422" else "Error"
                media.setdefault("schema", {"$ref": "#/components/schemas/" + schema})
                for key, value in fixture.get("headers", {}).items():
                    response.setdefault("headers", {})[key] = {
                        "schema": {"type": "string"},
                        "example": value,
                    }
    return mock


if __name__ == "__main__":
    (ROOT / "mocks/openapi.json").write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
