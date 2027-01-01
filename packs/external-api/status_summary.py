"""Aggregate two fixed, approved health feeds. Never accept endpoints from request data."""

from kit_adapters.common import IntegrationError
from kit_adapters.httpx_client import get_json


def summarize(sources, tokens, *, transport=None):
    if set(sources) != {"inventory", "orders"} or set(tokens) != set(sources):
        raise ValueError("Expected exactly two configured feeds")
    result = {}
    for name in ("inventory", "orders"):
        endpoint = sources[name]
        row = get_json(
            endpoint["domain"], endpoint["path"], tokens[name], transport=transport, timeout=3
        )
        if set(row) != {"available"} or type(row["available"]) is not bool:
            raise IntegrationError("Invalid status response")
        result[name] = row["available"]
    return {"available": all(result.values()), "services": result}
