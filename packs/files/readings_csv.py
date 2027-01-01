"""Small UTF-8 CSV readings only. No filenames, archives, formulas or disk writes."""

import csv
import io
import re
from decimal import Decimal


def parse_readings(data, permitted):
    if not isinstance(data, bytes) or not 0 < len(data) <= 65536:
        raise ValueError("Expected at most 65536 bytes")
    if not isinstance(permitted, (set, frozenset)):
        raise TypeError("Pass a set of authorized asset IDs")
    records = []
    try:
        rows = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        if next(rows, None) != ["asset", "temperature_c"]:
            raise ValueError("Invalid header")
        for row in rows:
            if len(records) >= 200 or len(row) != 2:
                raise ValueError("Invalid CSV shape or row limit")
            asset, raw = row
            if not re.fullmatch(r"[a-z][a-z0-9_-]{0,39}", asset):
                raise ValueError("Invalid asset")
            if asset not in permitted:
                raise PermissionError("Asset not authorized")
            if (
                not re.fullmatch(r"-?[0-9]{1,3}(?:\.[0-9]{1,3})?", raw)
                or not -100 <= Decimal(raw) <= 300
            ):
                raise ValueError("Invalid reading")
            records.append({"asset": asset, "temperature_c": float(raw)})
    except (csv.Error, UnicodeDecodeError):
        raise ValueError("Invalid CSV encoding or quoting") from None
    if not records:
        raise ValueError("Empty readings")
    return records
