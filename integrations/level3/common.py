"""Validation shared by the standalone templates."""

import json
import math
import re


class IntegrationError(RuntimeError):
    """Safe boundary error. Map to an application-specific response at the call site."""


def require(condition):
    if not condition:
        raise ValueError("Invalid integration input")


def parse_json(payload):
    """Reject duplicate keys, invalid Unicode bytes and non-finite numbers."""

    def unique(pairs):
        result = dict(pairs)
        require(len(pairs) == len(result))
        return result

    def finite(value):
        number = float(value)
        require(math.isfinite(number))
        return number

    return json.loads(
        payload.decode("utf-8"), object_pairs_hook=unique, parse_float=finite, parse_constant=finite
    )


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,39}", value))
    return value


def host(value):
    require(isinstance(value, str) and len(value) <= 253 and "." in value)
    require(
        all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in value.split(".")
        )
    )
    return value


def credential(value):
    require(isinstance(value, str) and re.fullmatch(r"[!-~]{1,4096}", value))
    return value


def seconds(value):
    require(type(value) in (float, int) and 0 < value <= 60 and math.isfinite(value))
    return value
