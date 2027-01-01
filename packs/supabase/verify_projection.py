"""Read a dedicated synthetic fixture after hosted access and RLS review."""

from kit_adapters.supabase import list_ids


def verify(domain, table, publishable_key, sessions, expected, *, approved=False, transport=None):
    if approved is not True:
        raise PermissionError("Separate hosted read approval required")
    if (
        not isinstance(sessions, (list, tuple))
        or len(sessions) != 2
        or not all(isinstance(token, str) and token.strip() for token in sessions)
        or sessions[0] == sessions[1]
        or not isinstance(expected, (list, tuple))
        or len(expected) != 2
        or not all(type(item) in (int, str) and 0 < len(str(item)) <= 128 for item in expected)
        or expected[0] == expected[1]
    ):
        raise ValueError("Use two distinct users with separate fixture IDs")
    for token, item in zip(sessions, expected, strict=True):
        ids = list_ids(domain, table, publishable_key, token, transport=transport)
        if len(ids) != 1 or type(ids[0]) is not type(item) or ids[0] != item:
            raise PermissionError("Unexpected user projection")
    return True
