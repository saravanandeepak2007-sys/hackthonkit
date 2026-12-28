"""Fixed origins from trusted configuration only. No URLs from request bodies."""

import re

import httpx

from .common import IntegrationError, credential, host, parse_json, require, seconds


def _request(url, headers, *, timeout, transport, body=None):
    limit = seconds(timeout)
    try:
        with httpx.Client(
            transport=transport,
            follow_redirects=False,
            trust_env=False,
            timeout=httpx.Timeout(limit, connect=min(2, limit)),
        ) as client:
            with client.stream(
                "GET" if body is None else "POST",
                url,
                headers={**headers, "Accept": "application/json", "Accept-Encoding": "identity"},
                json=body,
            ) as response:
                media = response.headers.get("content-type", "").split(";")[0].strip().lower()
                if (
                    response.status_code != 200
                    or media != "application/json"
                    or response.headers.get("content-encoding", "identity") != "identity"
                ):
                    raise IntegrationError("Unexpected upstream response")
                data = bytearray()
                for chunk in response.iter_raw():
                    if len(data) + len(chunk) > 65536:
                        raise IntegrationError("Upstream response too large")
                    data.extend(chunk)
                return parse_json(data)
    except (httpx.HTTPError, ValueError, RecursionError):
        raise IntegrationError("Upstream request failed") from None


def get_json(domain, path, token, *, transport=None, timeout=5):
    """Fetch one object. Callers must check the provider-specific response schema."""
    require(isinstance(path, str) and re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*", path))
    result = _request(
        f"https://{host(domain)}{path}",
        {"Authorization": "Bearer " + credential(token)},
        timeout=timeout,
        transport=transport,
    )
    if not isinstance(result, dict):
        raise IntegrationError("Expected object")
    return result
