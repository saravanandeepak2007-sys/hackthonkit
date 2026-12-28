from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, Field


class RemoteStatus(BaseModel):
    status: str = Field(min_length=1, max_length=40)


def fetch_status(base_url: str, transport=None) -> RemoteStatus:
    """base_url must come from trusted server configuration, never request input."""
    url = urlsplit(base_url)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username
        or url.password
        or url.query
        or url.fragment
    ):
        raise ValueError("Use a trusted HTTPS service base URL without credentials/query/fragment")
    with httpx.Client(
        base_url=base_url.rstrip("/") + "/",
        timeout=httpx.Timeout(5, connect=2),
        follow_redirects=False,
        trust_env=False,
        transport=transport,
    ) as client:
        with client.stream(
            "GET", "health", headers={"Accept": "application/json", "Accept-Encoding": "identity"}
        ) as response:
            response.raise_for_status()
            if response.headers.get("content-encoding", "identity") != "identity":
                raise ValueError("Compressed response not accepted")
            if response.headers.get("content-type", "").split(";")[0] != "application/json":
                raise ValueError("Expected JSON response")
            payload = bytearray()
            for chunk in response.iter_raw():
                if len(payload) + len(chunk) > 65536:
                    raise ValueError("Response exceeds 64 KiB")
                payload.extend(chunk)
            return RemoteStatus.model_validate_json(bytes(payload))
