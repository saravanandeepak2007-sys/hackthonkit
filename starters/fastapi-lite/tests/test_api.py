import secrets

import pytest
from app.core import Settings
from app.main import create_app
from app.models import User
from app.security import password_hasher
from fastapi.testclient import TestClient


@pytest.fixture()
def setup(tmp_path):
    settings = Settings(
        database_url="sqlite:///" + (tmp_path / "test.sqlite3").as_posix(), _env_file=None
    )
    app = create_app(settings)
    password = secrets.token_urlsafe(20)
    with TestClient(app, raise_server_exceptions=False) as client:
        with app.state.sessions() as db:
            for name, writer in [("alice", True), ("bob", True), ("reader", False)]:
                db.add(
                    User(
                        username=name,
                        password_hash=password_hasher.hash(password),
                        can_write=writer,
                    )
                )
            db.commit()
        yield client, settings, password, app


def test_health_and_crud(setup):
    client, _, password, _ = setup
    client.auth = ("alice", password)
    assert client.get("/health").json() == {"status": "ok"}
    response = client.post("/api/v1/items", json={"title": "Synthetic demo"})
    assert response.status_code == 201
    url = "/api/v1/items/" + str(response.json()["id"])
    assert client.get(url).json()["title"] == "Synthetic demo"
    assert len(client.get("/api/v1/items").json()) == 1
    assert client.put(url, json={"title": "Updated", "completed": True}).json()["completed"]
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


@pytest.mark.parametrize(
    "payload",
    [{"title": ""}, {"title": "   "}, {"title": "x" * 121}, {"title": "x", "owner_id": 2}],
)
def test_validation(setup, payload):
    client, _, password, _ = setup
    assert client.post("/api/v1/items", json=payload, auth=("alice", password)).status_code == 422


def test_authentication_and_permissions(setup):
    client, _, password, _ = setup
    assert client.get("/api/v1/items").status_code == 401
    for auth in [("alice", "wrong"), ("missing", password)]:
        assert client.get("/api/v1/items", auth=auth).status_code == 401
    assert (
        client.post("/api/v1/items", json={"title": "x"}, auth=("reader", password)).status_code
        == 403
    )
    result = client.post(
        "/api/v1/items", json={"title": "Private"}, auth=("alice", password)
    ).json()
    url = "/api/v1/items/" + str(result["id"])
    assert client.get("/api/v1/items", auth=("bob", password)).json() == []
    assert client.get(url, auth=("bob", password)).status_code == 404
    assert client.put(url, json={"title": "stolen"}, auth=("bob", password)).status_code == 404
    assert client.delete(url, auth=("bob", password)).status_code == 404


def test_persistence_across_app_instances(setup):
    client, settings, password, _ = setup
    result = client.post(
        "/api/v1/items", json={"title": "Persistent"}, auth=("alice", password)
    ).json()
    with TestClient(create_app(settings)) as restarted:
        assert (
            restarted.get("/api/v1/items/" + str(result["id"]), auth=("alice", password)).json()[
                "title"
            ]
            == "Persistent"
        )


def test_safe_error(setup):
    client, _, password, app = setup

    @app.get("/test-error")
    def error():
        raise RuntimeError("sensitive diagnostic")

    response = client.get("/test-error")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}


def test_cors_and_pagination(setup):
    client, _, password, _ = setup
    headers = {
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    assert client.options("/api/v1/items", headers=headers).status_code == 200
    headers["Origin"] = "https://untrusted.invalid"
    assert client.options("/api/v1/items", headers=headers).status_code == 400
    assert client.get("/api/v1/items?limit=1000", auth=("alice", password)).status_code == 422


@pytest.mark.parametrize("field", ["offset", "item_id", "completed"])
def test_wire_boundaries(setup, field):
    client, _, password, _ = setup
    client.auth = ("alice", password)
    url = "/api/v1/items"
    if field == "completed":
        response = client.post(url, json={"title": "demo", "completed": "false"})
        assert client.get(url).json() == []
    elif field == "offset":
        assert client.get(url, params={"offset": 2**63 - 1}).status_code == 200
        response = client.get(url, params={"offset": 2**63})
    else:
        assert client.get(url + "/" + str(2**63 - 1)).status_code == 404
        for verb in ("get", "put", "delete"):
            kwargs = {"json": {"title": "demo"}} if verb == "put" else {}
            assert client.request(verb, url + "/" + str(2**63), **kwargs).status_code == 422
        response = client.get(url + "/" + str(-(2**63) - 1))
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


def test_title_length_precedes_normalization(setup):
    client, _, password, _ = setup
    client.auth = ("alice", password)
    url = "/api/v1/items"
    first = client.post(url, json={"title": " " + "a" * 118 + " "})
    assert first.status_code == 201
    assert first.json()["title"] == "a" * 118
    for title in (" " + "x" * 120 + " ", "x" * 121, "\u2003", " \n\t"):
        assert client.post(url, json={"title": title}).status_code == 422
        assert (
            client.put(url + "/" + str(first.json()["id"]), json={"title": title}).status_code
            == 422
        )
    assert client.get(url).json() == [first.json()]
