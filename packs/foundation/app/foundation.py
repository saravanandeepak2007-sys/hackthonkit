"""Optional entry point for the generated FastAPI project."""

import re
from ipaddress import IPv4Address, IPv6Address
from urllib.parse import urlsplit

from fastapi import HTTPException
from pydantic import field_validator
from sqlalchemy import select

from .api import DB
from .core import Settings
from .main import create_app
from .models import Item, User
from .schemas import Error, Health


def canonical_host(host):
    if not host or "%" in host:
        raise ValueError("Expected a host without escapes or a zone ID")
    if ":" in host:
        return f"[{IPv6Address(host).compressed}]"
    # Browsers interpret numeric endings as IPv4, including legacy short forms.
    if re.fullmatch(r"[0-9]+|0x[0-9a-f]*", host.rsplit(".", 1)[-1]):
        return str(IPv4Address(host))
    if len(host) > 253 or not all(
        re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in host.split(".")
    ):
        raise ValueError("Expected an ASCII DNS name or a canonical IP address")
    return host


class FoundationSettings(Settings):
    @field_validator("cors_origins")
    @classmethod
    def exact_origins(cls, origins):
        for origin in origins:
            parts = urlsplit(origin)
            host = canonical_host(parts.hostname)
            port = parts.port
            if port is not None and port != {"http": 80, "https": 443}.get(parts.scheme):
                host += f":{port}"
            if (
                parts.scheme not in ("http", "https")
                or not parts.hostname
                or parts.username is not None
                or "*" in origin
                or "\\" in origin
                or any(ch.isspace() for ch in origin)
                or parts.port == 0
                or not origin.isascii()
                or not origin.isprintable()
                or origin != f"{parts.scheme}://{host}"
            ):
                raise ValueError("Expected an exact HTTP(S) origin")
        return origins


def build(settings=None, *, initialize_schema=True):
    app = create_app(settings or FoundationSettings(), initialize_schema=initialize_schema)

    @app.get("/ready", response_model=Health, responses={503: {"model": Error}})
    def ready(db: DB):
        try:
            db.execute(select(User).limit(0))
            db.execute(select(Item).limit(0))
        except Exception:
            raise HTTPException(503, "Database unavailable") from None
        return {"status": "ok"}

    return app


app = build()
