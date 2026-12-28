"""Use only after authentication, Origin validation and socket acceptance."""

import asyncio

from .common import IntegrationError, seconds
from .twin import validate


async def exchange(socket, event, allowed_asset, last_revision, *, timeout=3):
    update = validate(event, allowed_asset, last_revision)
    limit = seconds(timeout)
    try:
        async with asyncio.timeout(limit):
            await socket.send_json(update)
            reply = await socket.receive_json()
    except Exception:
        raise IntegrationError("State exchange interrupted") from None
    if (
        not isinstance(reply, dict)
        or type(reply.get("ack")) is not int
        or reply != {"ack": update["revision"]}
    ):
        raise IntegrationError("Unexpected acknowledgement")
    return reply["ack"]
