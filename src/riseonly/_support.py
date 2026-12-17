# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Shared Python adapters; no wire-field rewriting."""

import inspect
import json
import math
import re
from typing import Any


class _Unset:
    def __repr__(self) -> str:
        return "UNSET"


UNSET = _Unset()


def snake_name(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def options_dict(options=None, **kwargs) -> dict[str, Any]:
    return {**(options or {}), **kwargs}


def sdk_options(options=None, **kwargs) -> dict[str, Any]:
    values = options_dict(options, **kwargs)
    for camel in (
        "baseUrl",
        "requestTimeoutMs",
        "useCompatibleEndpoint",
        "requestId",
        "timeoutMs",
        "retryInitialInterval",
        "retryMaxInterval",
        "autoStart",
        "secretToken",
        "maxBodyBytes",
        "profilePhoto",
        "commandScope",
        "languageCode",
        "commandSets",
        "onUpdate",
        "onError",
    ):
        snake = snake_name(camel)
        if snake in values:
            if camel in values:
                raise TypeError(f"Specify only one of {camel} and {snake}")
            values[camel] = values.pop(snake)
    return values


def positive(value, name: str) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{name} must be a positive number")


async def invoke(handler, *args):
    result = handler(*args)
    return await result if inspect.isawaitable(result) else result


def _json_value(value):
    if isinstance(value, dict):
        return {k: _json_value(v) for k, v in value.items() if v is not UNSET}
    if isinstance(value, (tuple, list)):
        return [None if v is UNSET else _json_value(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def dumps(value) -> str:
    return json.dumps(
        _json_value(value), ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )


def loads(value: str):
    def reject_constant(token):
        raise ValueError(f"Invalid JSON constant: {token}")

    return json.loads(value, parse_constant=reject_constant)
