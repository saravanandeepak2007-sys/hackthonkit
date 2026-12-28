"""Non-streaming local inference for a preapproved, preloaded model."""

import re

from .common import IntegrationError, require
from .httpx_client import _request


def generate(model, prompt, *, transport=None, timeout=20):
    require(
        isinstance(model, str)
        and re.fullmatch(r"[a-z0-9][a-z0-9.:_-]{0,95}", model)
        and "cloud" not in model
    )
    require(isinstance(prompt, str) and 0 < len(prompt.strip()) and len(prompt) <= 2048)
    result = _request(
        "http://127.0.0.1:11434/api/generate",
        {},
        timeout=timeout,
        transport=transport,
        body={"model": model, "prompt": prompt, "stream": False, "options": {"num_predict": 128}},
    )
    if (
        not isinstance(result, dict)
        or result.get("done") is not True
        or not isinstance(result.get("response"), str)
        or not result["response"].strip()
        or len(result["response"]) > 8192
    ):
        raise IntegrationError("Invalid inference response")
    return result["response"]
