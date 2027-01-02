"""Network-free contract/storage regressions; HTTP tests remain separate."""
import importlib.util
from pathlib import Path
import sqlite3

import pytest
from pydantic import TypeAdapter, ValidationError

from api import ItemID, MAX_ITEM_ID, MIN_ITEM_ID, create_app


@pytest.mark.parametrize("value", [MIN_ITEM_ID, -1, 0, 1, MAX_ITEM_ID])
def test_storage_boundary_and_request_type_agree(value):
    parsed = TypeAdapter(ItemID).validate_python(str(value))
    with sqlite3.connect(":memory:") as connection:
        assert connection.execute("SELECT ?", (parsed,)).fetchone()[0] == value


@pytest.mark.parametrize("value", [MIN_ITEM_ID - 1, MAX_ITEM_ID + 1, 10**200, -(10**200)])
def test_sqlite_overflow_is_rejected_by_path_validation(value):
    with sqlite3.connect(":memory:") as connection:
        with pytest.raises(OverflowError):
            connection.execute("SELECT ?", (value,))
    with pytest.raises(ValidationError):
        TypeAdapter(ItemID).validate_python(str(value))


def test_every_id_operation_publishes_bounds_and_errors():
    schema = create_app().openapi()
    for method in ("get", "patch", "delete"):
        operation = schema["paths"]["/items/{item_id}"][method]
        parameter = next(p for p in operation["parameters"] if p["name"] == "item_id")
        assert parameter["schema"]["minimum"] == MIN_ITEM_ID
        assert parameter["schema"]["maximum"] == MAX_ITEM_ID
        assert {"404", "422"} <= operation["responses"].keys()
    for path, method in [("/items", "post"), ("/items/{item_id}", "patch")]:
        responses = schema["paths"][path][method]["responses"]
        assert responses["400"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/Error"}
        assert "422" in responses
    assert schema["components"]["schemas"]["ItemPatch"]["required"] == ["name"]
    assert schema["components"]["schemas"]["ItemInput"]["additionalProperties"] is False
    assert "500" not in str(schema["paths"])


def test_original_contract_is_health_only_and_unchanged():
    path = Path(__file__).resolve().parents[1] / "fastapi-lab/main.py"
    spec = importlib.util.spec_from_file_location("original_contract", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    schema = module.app.openapi()
    assert set(schema["paths"]) == {"/health"}
    assert set(schema["paths"]["/health"]) == {"get"}
    assert schema["components"]["schemas"]["HealthResponse"]["properties"]["status"]["const"] == "ok"
