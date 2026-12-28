"""Read a bounded id projection under the caller's RLS policies."""

import re

from .common import IntegrationError, credential, host, require
from .httpx_client import _request


def list_ids(domain, table, publishable_key, user_token, *, transport=None, timeout=5):
    require(host(domain).endswith(".supabase.co") and domain.count(".") == 2)
    require(re.fullmatch(r"[a-z][a-z0-9_]{0,39}", table))
    require(credential(publishable_key).startswith("sb_publishable_"))
    require(not credential(user_token).startswith("sb_"))
    rows = _request(
        f"https://{domain}/rest/v1/{table}?select=id&limit=20",
        {"apikey": publishable_key, "Authorization": "Bearer " + user_token},
        transport=transport,
        timeout=timeout,
    )
    if (
        not isinstance(rows, list)
        or len(rows) > 20
        or not all(
            isinstance(row, dict)
            and set(row) == {"id"}
            and type(row["id"]) in (str, int)
            and 0 < len(str(row["id"])) <= 128
            for row in rows
        )
    ):
        raise IntegrationError("Unexpected row projection")
    return [row["id"] for row in rows]
