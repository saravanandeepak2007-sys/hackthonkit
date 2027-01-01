"""Exercise only generated modules with synthetic input. No live providers."""

import json
import runpy
import sqlite3
import sys
from contextlib import closing
from types import SimpleNamespace

import httpx
import pytest
from jsonschema import Draft202012Validator

from integrations.level3.activate import plan
from integrations.level3.selector import load, select
from scripts.create_project import ROOT, assemble, generate


@pytest.mark.parametrize("starter", ["django-crud", "fastapi-lite"])
@pytest.mark.parametrize(
    "pack,profile",
    [
        ("ai", "ollama"),
        ("iot", "mqtt"),
        ("external-api", "httpx"),
        ("realtime", "twin"),
        ("files", None),
        ("postgres", "postgres"),
        ("supabase", "supabase"),
    ],
)
def test_minimal_export(starter, pack, profile):
    info, files = assemble(starter, [pack])
    base, _ = assemble(starter, [])
    assert info["packs"] == [pack]
    if profile is None:
        assert info["dependency_pins"] == base["dependency_pins"]
        assert not any(n.startswith("kit_adapters/") for n in files)
        return
    expected = plan([profile])
    assert info["adapters"] == [profile]
    assert set(json.loads(files["kit_adapters/config.example.json"])) == {profile}
    assert files["kit_adapters/requirements.lock"].decode().splitlines() == expected["pins"]
    assert {
        n.split("/")[1][:-3] for n in files if n.startswith("kit_adapters/") and n.endswith(".py")
    } == set(expected["modules"])
    pins = dict(pin.split()[0].split("==") for pin in expected["pins"])
    assert info["dependency_pins"] == {**base["dependency_pins"], **pins}
    assert info["evidence"][pack] == ("local-tested" if pack == "realtime" else "mock-tested")


@pytest.mark.parametrize(
    "name,pack",
    [("ai", "ai"), ("iot", "iot"), ("status-feeds", "external-api"), ("readings-csv", "files")],
)
def test_profile_selection(name, pack):
    brief = (
        load("cases/" + name + ".json")
        if name in {"ai", "iot"}
        else json.loads((ROOT / "resources/level4/cases" / (name + ".json")).read_bytes())
    )
    result = select(brief)
    assert not result["blockers"] and pack in result["recommended_packs"]
    for option in result["options"]:
        assert pack in option["packs"]
        assert assemble(option["starter"], option["packs"])[0]["packs"] == option["packs"]


@pytest.fixture
def exported(tmp_path, monkeypatch):
    # Each disposable export must resolve its own adapter package.
    for key in tuple(sys.modules):
        if key == "kit_adapters" or key.startswith("kit_adapters."):
            monkeypatch.delitem(sys.modules, key)

    def build(*packs):
        path = tmp_path / "demo"
        generate("fastapi-lite", list(packs), path, approved=True)
        monkeypatch.syspath_prepend(str(path))
        return path

    yield build
    for key in tuple(sys.modules):
        if key == "kit_adapters" or key.startswith("kit_adapters."):
            sys.modules.pop(key)


def validate(root, pack, value):
    schema = (
        "kit_adapters/state.schema.json"
        if pack in {"iot", "realtime"}
        else f"contracts/{pack}.schema.json"
    )
    Draft202012Validator(json.loads((root / schema).read_bytes())).validate(value)


def mock_json(handler):
    class Raw(httpx.SyncByteStream):
        def __init__(self, body):
            self.body = body

        def __iter__(self):
            yield json.dumps(self.body).encode()

    return httpx.MockTransport(
        lambda request: httpx.Response(
            200, headers={"Content-Type": "application/json"}, stream=Raw(handler(request))
        )
    )


def test_external_status(exported):
    path = exported("external-api")
    from kit_adapters.common import IntegrationError

    sources = json.loads((path / "examples/external-api.json").read_bytes())
    tokens = {k: "demo-" + k for k in sources}
    summary = runpy.run_path(str(path / "status_summary.py"))["summarize"]

    def serve(req):
        name = "inventory" if req.url.host == "stock.example.invalid" else "orders"
        assert req.headers["Authorization"] == "Bearer " + tokens[name]
        return {"available": name == "inventory"}

    result = summary(sources, tokens, transport=mock_json(serve))
    validate(path, "external-api", result)
    assert result == {"available": False, "services": {"inventory": True, "orders": False}}
    with pytest.raises(IntegrationError):
        summary(sources, tokens, transport=mock_json(lambda r: {"available": 1}))
    with pytest.raises(ValueError):
        summary(sources, {}, transport=mock_json(serve))


def test_ai_rehearsal(exported):
    path = exported("ai")
    from kit_adapters.common import IntegrationError

    cfg = json.loads((path / "examples/ai.json").read_bytes())
    reply = runpy.run_path(str(path / "assistant_reply.py"))["reply"]

    def model(req):
        assert str(req.url) == "http://127.0.0.1:11434/api/generate"
        body = json.loads(req.content)
        assert body["model"] == cfg["model"] and body["prompt"].endswith(cfg["question"])
        assert body["stream"] is False and body["options"]["num_predict"] == 128
        return {"done": True, "response": "Synthetic result"}

    def offline(req):
        raise httpx.ConnectError("private diagnostic")

    with pytest.raises(ValueError):
        reply(cfg["model"], "x" * 1001, transport=mock_json(model))
    with pytest.raises(IntegrationError, match="Upstream request failed"):
        reply(**cfg, transport=httpx.MockTransport(offline))
    with pytest.raises(IntegrationError):
        reply(**cfg, transport=mock_json(lambda req: {"done": False}))
    result = reply(**cfg, transport=mock_json(model))
    validate(path, "ai", result)
    assert result == {"answer": "Synthetic result", "model": cfg["model"]}


def test_iot_rehearsal(exported):
    path = exported("iot", "realtime")
    cfg = json.loads((path / "examples/iot.json").read_bytes())
    event = json.loads((path / "kit_adapters/state.example.json").read_bytes())
    feed = runpy.run_path(str(path / "device_feed.py"))["DeviceFeed"]
    frames = runpy.run_path(str(path / "stream_state.py"))["state_frames"]
    msg = SimpleNamespace(
        topic="demo/sensor_1/state", payload=json.dumps(event).encode(), retain=False
    )
    stream = feed(**cfg)
    with pytest.raises(PermissionError):
        stream.consume(SimpleNamespace(**{**vars(msg), "retain": True}), pytest.fail)
    with pytest.raises(PermissionError):
        stream.consume(SimpleNamespace(**{**vars(msg), "topic": "demo/other/state"}), pytest.fail)

    def offline(row):
        raise OSError("write failed")

    with pytest.raises(OSError):
        stream.consume(msg, offline)
    assert stream.revision == cfg["last_revision"]
    db = path / "events.sqlite3"
    with closing(sqlite3.connect(db)) as connection:
        connection.execute(
            "CREATE TABLE readings(asset TEXT, revision INTEGER, payload TEXT, PRIMARY KEY(asset,revision))"
        )

        def persist(row):
            with connection:
                connection.execute(
                    "INSERT INTO readings VALUES(?,?,?)",
                    (row["asset"], row["revision"], json.dumps(row)),
                )

        accepted = stream.consume(msg, persist)
        validate(path, "iot", accepted)
    with closing(sqlite3.connect(db)) as connection:
        rev, payload = connection.execute(
            "SELECT revision,payload FROM readings WHERE asset=?", (cfg["asset"],)
        ).fetchone()
        assert json.loads(payload) == event
        with pytest.raises(ValueError):
            feed(cfg["asset"], rev).consume(msg, pytest.fail)
    (frame,) = frames([event], **cfg)
    assert frame.startswith(b"id: 2\nevent: state\ndata: ") and frame.endswith(b"\n\n")
    validate(path, "realtime", json.loads(frame.split(b"data: ")[1]))
    assert len(list(frames((dict(event, revision=n) for n in range(2, 61)), **cfg))) == 50
    with pytest.raises(PermissionError):
        list(frames([event], "other"))
    with pytest.raises(ValueError):
        list(frames([event, event], **cfg))


def test_file_batch(exported):
    path = exported("files")
    cfg = json.loads((path / "examples/files.json").read_bytes())
    parse = runpy.run_path(str(path / "readings_csv.py"))["parse_readings"]
    permitted = set(cfg["permitted"])
    ok = cfg["csv"].encode()
    batch = parse(ok, permitted)
    validate(path, "files", batch)
    assert batch == [{"asset": "sensor_1", "temperature_c": 23.5}]
    with pytest.raises(PermissionError):
        parse(ok + b"other,1\n", permitted)
    for suffix in [
        b'"a',
        b"\xff",
        b"sensor_1,=1",
        b"sensor_1,301",
        b"sensor_1,NaN",
        b"sensor_1,0,2",
        b"sensor_1,0\n" * 200,
        b"a" * 65536,
    ]:
        with pytest.raises(ValueError):
            parse(ok + suffix, permitted)
    assert len(parse(ok + b"sensor_1,-100\n" * 199, permitted)) == 200
