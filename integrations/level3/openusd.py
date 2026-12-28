"""Update a trusted, pre-bound Usd.Attribute in the caller's edit layer."""

from .common import IntegrationError
from .twin import validate


def apply_reading(attribute, event, allowed_asset, last_revision):
    reading = validate(event, allowed_asset, last_revision)
    try:
        success = attribute.Set(float(reading["value"]))
    except Exception:
        raise IntegrationError("Scene update failed") from None
    if not success:
        raise IntegrationError("Scene update rejected")
    return reading["revision"]
