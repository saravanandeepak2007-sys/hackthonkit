import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import Item, MAX_ITEM_ID, MIN_ITEM_ID, create_app
from sqlmodel import Session, SQLModel, create_engine


@pytest.fixture
def client():
    with TestClient(create_app()) as client:
        yield client


def test_existing_fastapi_health():
    path = Path(__file__).resolve().parents[1] / "fastapi-lab" / "main.py"
    spec = importlib.util.spec_from_file_location("existing_lab_main", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with TestClient(module.app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert "/health" in client.get("/openapi.json").json()["paths"]


def test_crud(client):
    assert client.get("/items").json() == []
    response = client.post("/items", json={"name": "rehearsal"})
    assert response.status_code == 201
    item = response.json()
    url = f'/items/{item["id"]}'
    assert client.get(url).json() == item
    assert client.patch(url, json={"name": "updated", "done": True}).json()["done"] is True
    assert client.get("/items", params={"q": "updated"}).json()[0]["name"] == "updated"
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.get("/items").json() == []


@pytest.mark.parametrize("body", [{"name": ""}, {}, {"name": "x", "unexpected": True}])
def test_invalid_input(client, body):
    assert client.post("/items", json=body).status_code == 422
    assert client.get("/items").json() == []


def test_missing_and_invalid_ids(client):
    for method in ("get", "patch", "delete"):
        kwargs = {"json": {"name": "x"}} if method == "patch" else {}
        assert getattr(client, method)("/items/999", **kwargs).status_code == 404
    assert client.get("/items/invalid").status_code == 422


def test_sqlmodel_persistence_after_engine_reopen(tmp_path):
    url = f'sqlite:///{(tmp_path / "items.sqlite3").as_posix()}'
    with TestClient(create_app(url)) as first:
        item = first.post("/items", json={"name": "persisted"}).json()
    with TestClient(create_app(url)) as reopened:
        assert reopened.get(f'/items/{item["id"]}').json() == item


def test_mock_health_and_schema(client):
    assert client.get("/health").json() == {"status": "mock-ok"}
    schema = client.get("/openapi.json").json()
    assert schema["openapi"].startswith("3.")
    assert len([op for path in schema["paths"].values() for op in path.values()]) == 6


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
@pytest.mark.parametrize("item_id", [
    str(MAX_ITEM_ID + 1), str(MIN_ITEM_ID - 1), "9" * 200,
    "-" + "9" * 200, "invalid", "1.5", "NaN", "Infinity", "1e10", "true",
])
def test_invalid_ids_are_422_without_mutation(client, method, item_id):
    original = client.post("/items", json={"name": "unchanged"}).json()
    kwargs = {"json": {"name": "replacement"}} if method == "patch" else {}
    response = getattr(client, method)(f"/items/{item_id}", **kwargs)
    assert response.status_code == 422, response.text
    assert any(error["loc"] == ["path", "item_id"] for error in response.json()["detail"])
    assert client.get("/items").json() == [original]


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
@pytest.mark.parametrize("item_id", [MIN_ITEM_ID, MIN_ITEM_ID + 1, -1, 0, MAX_ITEM_ID - 1, MAX_ITEM_ID])
def test_missing_in_range_ids_remain_404(client, method, item_id):
    kwargs = {"json": {"name": "replacement"}} if method == "patch" else {}
    response = getattr(client, method)(f"/items/{item_id}", **kwargs)
    assert response.status_code == 404
    assert response.json() == {"detail": "Item not found"}


@pytest.mark.parametrize("item_id", [MIN_ITEM_ID, 0, MAX_ITEM_ID])
def test_existing_boundary_ids_support_crud(tmp_path, item_id):
    database_url = f'sqlite:///{(tmp_path / "boundary.sqlite3").as_posix()}'
    engine = create_engine(database_url)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Item(id=item_id, name="boundary"))
        session.commit()
    engine.dispose()
    with TestClient(create_app(database_url)) as client:
        url = f"/items/{item_id}"
        assert client.get(url).json() == {"id": item_id, "name": "boundary", "done": False}
        response = client.patch(url, json={"name": "updated", "done": True})
        assert response.status_code == 200 and response.json()["done"] is True
        assert client.delete(url).status_code == 204
        assert client.get(url).status_code == 404


@pytest.mark.parametrize("method", ["post", "patch"])
@pytest.mark.parametrize("body,status", [
    (b"\xff", 400), (b"\xc3", 400),
    (b'{"name":', 422), (b"", 422), (b"null", 422), (b"[]", 422),
    (b'{"name":""}', 422), (b'{"name":null}', 422), (b'{"name":123}', 422),
    (b'{"name":"x","unexpected":true}', 422),
    (b'{"name":"x","done":{}}', 422), (b'{"done":true}', 422),
    (b'{"name":"' + b"x" * 81 + b'"}', 422),
])
def test_malformed_bodies_match_documented_errors_and_do_not_mutate(client, method, body, status):
    original = client.post("/items", json={"name": "unchanged"}).json()
    path = "/items" if method == "post" else f'/items/{original["id"]}'
    response = getattr(client, method)(path, content=body, headers={"Content-Type": "application/json"})
    assert response.status_code == status, response.text
    if status == 400:
        assert response.json() == {"detail": "There was an error parsing the body"}
    else:
        assert isinstance(response.json()["detail"], list)
    contract_path = "/items" if method == "post" else "/items/{item_id}"
    assert str(status) in client.get("/openapi.json").json()["paths"][contract_path][method]["responses"]
    assert client.get("/items").json() == [original]


@pytest.mark.parametrize("method", ["post", "patch"])
def test_wrong_content_type_remains_422(client, method):
    original = client.post("/items", json={"name": "unchanged"}).json()
    path = "/items" if method == "post" else f'/items/{original["id"]}'
    response = getattr(client, method)(path, content='{"name":"x"}', headers={"Content-Type": "text/plain"})
    assert response.status_code == 422
    assert client.get("/items").json() == [original]


def test_patch_omitted_done_preserves_existing_value(client):
    item = client.post("/items", json={"name": "old", "done": True}).json()
    updated = client.patch(f'/items/{item["id"]}', json={"name": "new"})
    assert updated.status_code == 200
    assert updated.json() == {**item, "name": "new"}
