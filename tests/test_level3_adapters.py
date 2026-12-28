"""Synthetic Level 3 boundaries. No live driver, broker, model or cloud account."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from jsonschema import Draft202012Validator, ValidationError

from integrations.level3 import (
    cache,
    httpx_client,
    mqtt,
    ollama,
    openusd,
    postgres,
    socket_state,
    supabase,
    twin,
)
from integrations.level3.common import IntegrationError
from integrations.level3.selector import load

CONFIG = load("config.example.json")
EVENT = load("state.example.json")
ACCESS = CONFIG["twin"]


class Raw(httpx.SyncByteStream):
    def __init__(self, data):
        self.data = data

    def __iter__(self):
        yield self.data[:10]
        yield self.data[10:]


def transport(data, *, status=200, media="application/json", encoding="identity", calls=None):
    def handle(request):
        if calls is not None:
            calls.append(request)
        content = data if isinstance(data, bytes) else json.dumps(data).encode()
        return httpx.Response(
            status,
            stream=Raw(content),
            headers={
                "Content-Type": media,
                "Content-Encoding": encoding,
                "Location": "https://elsewhere.invalid",
            },
        )

    return httpx.MockTransport(handle)


def timeout(request):
    raise httpx.ReadTimeout("sensitive upstream detail", request=request)


def test_httpx_authenticated_and_bounded():
    calls = []
    result = httpx_client.get_json(
        **CONFIG["httpx"], token="synthetic", transport=transport({"ok": True}, calls=calls)
    )
    assert result == {"ok": True}
    req = calls[0]
    assert req.headers["authorization"] == "Bearer synthetic"
    assert str(req.url) == "https://api.example.invalid/v1/status"
    assert req.extensions["timeout"]["connect"] == 2
    for bad in [
        "evil.invalid@host.invalid",
        "a.invalid:80",
        "http://a.invalid",
        "local",
        "a.invalid/",
    ]:
        with pytest.raises(ValueError):
            httpx_client.get_json(bad, "/x", "synthetic", transport=transport({}))
    for path in ["//evil.invalid", "/../x", "/x?key=1", "/x#fragment"]:
        with pytest.raises(ValueError):
            httpx_client.get_json("a.invalid", path, "synthetic", transport=transport({}))


@pytest.mark.parametrize(
    "mock",
    [
        transport({}, status=302),
        transport({}, status=500),
        transport({}, encoding="gzip"),
        transport({}, media="text/html"),
        transport(b"!"),
        transport(b" " * 65536 + b"{}"),
        transport([]),
        httpx.MockTransport(timeout),
    ],
)
def test_httpx_failures(mock):
    with pytest.raises(IntegrationError) as caught:
        httpx_client.get_json(**CONFIG["httpx"], token="synthetic", transport=mock)
    assert "synthetic" not in str(caught.value) and "sensitive" not in str(caught.value)


def test_supabase_user_scope():
    calls = []
    args = dict(
        **CONFIG["supabase"], publishable_key="sb_publishable_example", user_token="fake-user"
    )
    assert supabase.list_ids(**args, transport=transport([{"id": 2}], calls=calls)) == [2]
    req = calls[0]
    assert req.headers["apikey"] == args["publishable_key"]
    assert req.headers["authorization"] == "Bearer fake-user"
    assert req.url.path == "/rest/v1/items" and req.url.params["limit"] == "20"
    for key in ["publishable_key", "user_token"]:
        with pytest.raises(ValueError):
            supabase.list_ids(**{**args, key: "sb_secret_example"}, transport=transport([]))
    for mock in [
        transport([], status=403),
        transport([{"id": True}]),
        transport([{"id": 2}] * 21),
        httpx.MockTransport(timeout),
    ]:
        with pytest.raises(IntegrationError):
            supabase.list_ids(**args, transport=mock)


def test_ollama_local_only():
    calls = []
    assert (
        ollama.generate(
            **CONFIG["ollama"], transport=transport({"response": "ok", "done": True}, calls=calls)
        )
        == "ok"
    )
    req = calls[0]
    assert str(req.url) == "http://127.0.0.1:11434/api/generate" and req.method == "POST"
    assert json.loads(req.content)["stream"] is False
    for mock in [
        transport({"done": False}),
        transport({"done": True, "response": 0}),
        httpx.MockTransport(timeout),
    ]:
        with pytest.raises(IntegrationError):
            ollama.generate(**CONFIG["ollama"], transport=mock)
    with pytest.raises(ValueError):
        ollama.generate("example:cloud", "prompt", transport=transport({}))


def test_postgres_configuration():
    factory = Mock()
    conn = postgres.connect(**CONFIG["postgres"], password="synthetic", factory=factory)
    assert conn is factory.return_value
    options = factory.call_args.kwargs
    assert options["sslmode"] == "verify-full" and options["connect_timeout"] == 3
    assert "statement_timeout=5000" in options["options"]
    factory.side_effect = TimeoutError("private")
    with pytest.raises(IntegrationError, match="Database connection failed"):
        postgres.connect(**CONFIG["postgres"], password="synthetic", factory=factory)
    with pytest.raises(ValueError):
        postgres.connect(
            **{**CONFIG["postgres"], "ca_file": ""}, password="synthetic", factory=factory
        )


def test_redis_scoped_cache():
    factory = Mock()
    c = cache.client(**CONFIG["redis"], password="synthetic", factory=factory)
    options = factory.call_args.kwargs
    assert options["ssl"] and options["ssl_check_hostname"] and options["socket_timeout"] == 2
    assert cache.write(c, "alpha", "k", "value")
    c.set.assert_called_once_with("demo:alpha:k", "value", ex=60)
    c.get.return_value = "value"
    assert cache.read(c, "alpha", "k") == "value"
    c.get.side_effect = c.set.side_effect = TimeoutError()
    assert cache.read(c, "beta", "k") is None
    c.get.assert_called_with("demo:beta:k")
    assert not cache.write(c, "beta", "k", "value")
    with pytest.raises(ValueError):
        cache.write(c, "a", "k", "v", ttl=0)
    with pytest.raises(ValueError):
        cache.read(c, "a:b", "k")


def test_twin_schema_and_authority():
    schema = load("state.schema.json")
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    validator.validate(EVENT)
    assert twin.decode(json.dumps(EVENT).encode(), **ACCESS) == EVENT
    with pytest.raises(PermissionError):
        twin.validate(EVENT, "other", 0)
    with pytest.raises(ValueError):
        twin.validate(EVENT, EVENT["asset"], EVENT["revision"])
    duplicate = json.dumps(EVENT).replace('{"version"', '{"asset":"other","version"').encode()
    for body in (b"{}", b"?" * 2049, b"not-json", duplicate):
        with pytest.raises(ValueError):
            twin.decode(body, **ACCESS)


@pytest.mark.parametrize(
    "delta",
    [
        {"version": 2},
        {"asset": "../x"},
        {"value": True},
        {"value": 301},
        {"units": "F"},
        {"metric": "x"},
        {"time_ms": -1},
        {"revision": 0},
        {"revision": 2**53},
    ],
)
def test_contract_rejects_invalid(delta):
    event = {**EVENT, **delta}
    with pytest.raises(ValidationError):
        Draft202012Validator(load("state.schema.json")).validate(event)
    with pytest.raises(ValueError):
        twin.validate(event, **ACCESS)


def test_openusd_bound_attribute():
    attribute = Mock()
    assert openusd.apply_reading(attribute, EVENT, **CONFIG["openusd"]) == 2
    attribute.Set.assert_called_once_with(23.5)
    with pytest.raises(PermissionError):
        openusd.apply_reading(attribute, EVENT, "other", 0)
    attribute.Set.assert_called_once()
    attribute.Set.return_value = False
    with pytest.raises(IntegrationError):
        openusd.apply_reading(attribute, EVENT, **ACCESS)


def test_mqtt_scoped_qos_and_confirmation():
    client = mqtt.configure(**CONFIG["mqtt"], password="synthetic", factory=Mock())
    client.tls_set.assert_called_once_with(ca_certs="demo-ca.pem")
    assert client.connect_timeout == 3
    client.subscribe.return_value = (0, 41)
    assert mqtt.subscribe(client, "sensor_1") == 41
    client.subscribe.assert_called_once_with("demo/sensor_1/state", qos=1)
    ack = client.publish.return_value
    ack.rc = 0
    ack.mid = 42
    ack.is_published.return_value = True
    assert mqtt.publish(client, EVENT, "sensor_1", 1) == 42
    ack.wait_for_publish.assert_called_once_with(timeout=3)
    channel, payload = client.publish.call_args.args
    assert client.publish.call_args.kwargs == {"qos": 1, "retain": False}
    message = SimpleNamespace(topic=channel, payload=payload, retain=False)
    assert mqtt.receive(message, "sensor_1", 1) == EVENT
    with pytest.raises(PermissionError):
        mqtt.receive(message, "sensor_2", 1)
    with pytest.raises(ValueError):
        mqtt.subscribe(client, "#")
    client.subscribe.return_value = (1, 0)
    with pytest.raises(IntegrationError):
        mqtt.subscribe(client, "sensor_1")
    ack.is_published.return_value = False
    with pytest.raises(IntegrationError):
        mqtt.publish(client, EVENT, "sensor_1", 1)


def test_websocket_exchange():
    class Socket:
        async def send_json(self, data):
            assert data == EVENT

        async def receive_json(self):
            if self.answer is None:
                await asyncio.sleep(1)
            return self.answer

    sock = Socket()
    sock.answer = {"ack": 2}
    assert asyncio.run(socket_state.exchange(sock, EVENT, **ACCESS, **CONFIG["websocket"])) == 2
    for answer in [{"ack": 1}, None]:
        sock.answer = answer
        with pytest.raises(IntegrationError):
            asyncio.run(socket_state.exchange(sock, EVENT, **ACCESS, timeout=0.02))
    with pytest.raises(PermissionError):
        asyncio.run(socket_state.exchange(sock, EVENT, "other", 1))


@pytest.mark.parametrize(
    ("field", "value", "valid"),
    [
        ("version", 1.0, True),
        ("revision", 2.0, True),
        ("time_ms", 0.0, True),
        ("revision", 9007199254740991, True),
        ("time_ms", 9007199254740991, True),
        ("value", -100, True),
        ("value", 300.0, True),
        ("asset", "a", True),
        ("asset", "a" * 40, True),
        ("asset", "a_0-z", True),
        ("version", 1.5, False),
        ("revision", 2.5, False),
        ("time_ms", 0.5, False),
        ("revision", 0, False),
        ("revision", 9007199254740992, False),
        ("time_ms", -1, False),
        ("time_ms", 9007199254740992, False),
        ("value", -100.01, False),
        ("value", 300.01, False),
        ("asset", "sensor_1\n", False),
        ("asset", "sensor_1\r\n", False),
        ("asset", "a" * 41, False),
        ("asset", "", False),
        ("asset", "A", False),
        ("asset", "0a", False),
        ("asset", "a b", False),
        ("asset", "a/b", False),
        ("asset", "a?", False),
    ]
    + [(field, value, False) for field in EVENT for value in (None, True, [], {})]
    + [(field, "2", False) for field in ("version", "revision", "time_ms", "value")],
)
def test_state_schema_runtime_equivalence(field, value, valid):
    event = {**EVENT, field: value}
    validator = Draft202012Validator(load("state.schema.json"))
    assert validator.is_valid(event) is valid
    if valid:
        result = twin.decode(json.dumps(event).encode(), event["asset"], 0)
        assert result == event
        for key in ("version", "revision", "time_ms"):
            assert type(result[key]) is int
        assert type(event[field]) is type(value)
    else:
        with pytest.raises(ValueError):
            twin.decode(json.dumps(event).encode(), EVENT["asset"], 0)


@pytest.mark.parametrize("field", list(EVENT) + ["extra"])
def test_state_required_and_extra_fields(field):
    event = dict(EVENT)
    if field == "extra":
        event[field] = 1
    else:
        del event[field]
    assert not Draft202012Validator(load("state.schema.json")).is_valid(event)
    with pytest.raises(ValueError):
        twin.validate(event, **ACCESS)


@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_state_non_json_numbers(constant):
    body = json.dumps(EVENT).replace("23.5", constant).encode()
    with pytest.raises(ValueError):
        twin.decode(body, **ACCESS)
