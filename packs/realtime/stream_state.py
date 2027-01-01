"""Bounded SSE encoding for an already authenticated, authorized state stream."""

import json
from itertools import islice

from kit_adapters.twin import validate


def state_frames(events, asset, last_revision=0):
    """Yield at most 50 frames per connection. The caller owns idle timeout and disconnect."""
    for event in islice(events, 50):
        row = validate(event, asset, last_revision)
        last_revision = row["revision"]
        payload = json.dumps(row, separators=(",", ":"), allow_nan=False)
        yield f"id: {last_revision}\nevent: state\ndata: {payload}\n\n".encode()
