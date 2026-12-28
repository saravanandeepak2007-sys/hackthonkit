"""Single synthetic reading. Compare and persist revisions atomically in the caller."""

import math

from .common import identifier, parse_json, require

MAX_SAFE = (1 << 53) - 1


def integer(value):
    """JSON Schema integers include finite integral floats, but exclude booleans."""
    require(type(value) is int or (type(value) is float and value.is_integer()))
    return int(value)


def validate(event, allowed_asset, last_revision):
    require(
        isinstance(event, dict)
        and set(event) == {"version", "asset", "metric", "value", "revision", "time_ms"}
    )
    event = event.copy()
    for field in ("version", "time_ms", "revision"):
        event[field] = integer(event[field])
    require(event["version"] == 1)
    require(0 <= event["time_ms"] <= MAX_SAFE)
    require(type(last_revision) is int and 0 <= last_revision < event["revision"] <= MAX_SAFE)
    require(event["metric"] == "temperature_c")
    v = event["value"]
    require(type(v) in (int, float) and -100 <= v <= 300 and math.isfinite(v))
    if identifier(event["asset"]) != identifier(allowed_asset):
        raise PermissionError("Asset access denied")
    return event.copy()


def decode(payload, allowed_asset, last_revision):
    require(isinstance(payload, bytes) and 0 < len(payload) <= 2048)
    try:
        event = parse_json(payload)
    except (ValueError, RecursionError):
        raise ValueError("Invalid event encoding") from None
    return validate(event, allowed_asset, last_revision)
