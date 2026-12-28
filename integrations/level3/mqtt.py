"""Paho v2 pattern. The owner supervises connect_async, the network loop and teardown."""

import json

from .common import IntegrationError, credential, host, identifier, require, seconds
from .twin import decode, validate


def configure(domain, username, password, ca_file, *, factory=None):
    host(domain)
    identifier(username)
    credential(password)
    require(ca_file)
    if factory is None:
        import paho.mqtt.client as mqtt

        def factory():
            return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, reconnect_on_failure=False)

    try:
        client = factory()
        client.username_pw_set(username, password)
        client.tls_set(ca_certs=str(ca_file))
        client.connect_timeout = 3
        client.max_queued_messages_set(32)
        client.connect_async(domain, port=8883, keepalive=30)
        return client
    except Exception:
        raise IntegrationError("MQTT configuration failed") from None


def topic(asset):
    return f"demo/{identifier(asset)}/state"


def subscribe(client, asset):
    channel = topic(asset)
    try:
        code, mid = client.subscribe(channel, qos=1)
    except Exception:
        raise IntegrationError("Subscription failed") from None
    if code != 0:
        raise IntegrationError("Subscription rejected")
    return mid  # Queued only. Match on_subscribe and inspect reason codes.


def receive(message, asset, last_revision):
    if message.topic != topic(asset) or message.retain:
        raise PermissionError("Unexpected topic or retained event")
    return decode(message.payload, asset, last_revision)


def publish(client, event, asset, last_revision, *, timeout=3):
    limit = seconds(timeout)
    body = json.dumps(validate(event, asset, last_revision)).encode()
    try:
        sent = client.publish(topic(asset), body, qos=1, retain=False)
        sent.wait_for_publish(timeout=limit)
        if sent.rc == 0 and sent.is_published():
            return sent.mid
    except Exception:
        raise IntegrationError("Publish failed") from None
    raise IntegrationError("Publish unconfirmed")
