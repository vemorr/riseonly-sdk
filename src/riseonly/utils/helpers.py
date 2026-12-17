# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Command, deep-link and Mini App signature helpers."""

import hashlib
import hmac
import math
import re
import time
import uuid
from urllib.parse import parse_qsl, urlsplit

from pyuca import Collator

_COMMAND_RE = re.compile(r"^/([A-Za-z0-9_]+)(?:@([A-Za-z0-9_]+))?(?:\s+([\s\S]*))?$")
_START_RE = re.compile(r"^/start(?:@[A-Za-z0-9_]+)?[ \t]+([A-Za-z0-9_-]{1,64})$")
_COLLATOR = Collator()


def getStartPayload(message: dict) -> str | None:
    match = _START_RE.fullmatch((message.get("text") or "").strip())
    return match[1] if match else None


def parseCommand(text: str | None = None) -> dict | None:
    match = _COMMAND_RE.fullmatch((text or "").strip())
    if not match:
        return None
    return {"command": match[1].lower(), "target": match[2], "args": (match[3] or "").strip()}


def isGroupChat(chat: dict | None = None) -> bool:
    return ((chat or {}).get("type") or "").lower() in {"group", "supergroup", "channel"}


def serializeCommandScope(scope=None) -> str | None:
    if scope is None or isinstance(scope, str):
        return scope
    if scope["type"] == "chat":
        chat_id = (scope.get("chat_id") or "").strip()
        if not chat_id:
            raise ValueError("chat_id is required for a chat command scope")
        return f"chat:{chat_id}"
    return scope["type"]


def parseInitData(encoded: str) -> dict[str, str]:
    return dict(parse_qsl(encoded.removeprefix("?"), keep_blank_values=True))


def buildInitDataCheckString(fields: dict[str, str]) -> str:
    return "\n".join(
        f"{key}={fields[key]}" for key in sorted(fields, key=_COLLATOR.sort_key) if key != "hash"
    )


def deriveInitDataSecret(botToken: str) -> bytes:
    return hmac.new(b"WebAppData", botToken.encode(), hashlib.sha256).digest()


def signInitData(botToken: str, dataCheckString: str) -> str:
    return hmac.new(
        deriveInitDataSecret(botToken), dataCheckString.encode(), hashlib.sha256
    ).hexdigest()


def _js_number(value):
    if value is None:
        return math.nan
    value = value.strip()
    if not value:
        return 0.0
    try:
        if value.lower().startswith(("0x", "0b", "0o")):
            return float(int(value, 0))
        return float(value)
    except ValueError:
        return math.nan


def verifyInitData(botToken: str, encoded: str) -> dict[str, str]:
    fields = parseInitData(encoded)
    signature = fields.get("hash")
    if not signature:
        raise ValueError("init data hash is missing")
    if not re.fullmatch(r"[0-9a-f]{64}", signature):
        raise ValueError("init data signature is invalid")
    expected = signInitData(botToken, buildInitDataCheckString(fields))
    if not hmac.compare_digest(signature, expected):
        raise ValueError("init data signature is invalid")
    auth_date = _js_number(fields.get("auth_date"))
    expires_at = _js_number(fields.get("expires_at"))
    if (
        not all(
            math.isfinite(n) and n == int(n) and abs(n) <= 2**53 - 1
            for n in (auth_date, expires_at)
        )
        or expires_at <= auth_date
    ):
        raise ValueError("init data timestamps are invalid")
    if expires_at < int(time.time() * 1000):
        raise ValueError("init data has expired")
    return fields


def extractInitDataFromLaunchUrl(launchUrl: str) -> str | None:
    url = urlsplit(launchUrl)
    if not url.scheme:
        raise ValueError("Invalid URL")
    return next(
        (
            value
            for key, value in parse_qsl(url.fragment, keep_blank_values=True)
            if key == "riseonlyInitData"
        ),
        None,
    )


def createRequestId() -> str:
    return str(uuid.uuid4())


get_start_payload = getStartPayload
parse_command = parseCommand
is_group_chat = isGroupChat
serialize_command_scope = serializeCommandScope
parse_init_data = parseInitData
build_init_data_check_string = buildInitDataCheckString
derive_init_data_secret = deriveInitDataSecret
sign_init_data = signInitData
verify_init_data = verifyInitData
extract_init_data_from_launch_url = extractInitDataFromLaunchUrl
create_request_id = createRequestId

__all__ = [
    "getStartPayload",
    "parseCommand",
    "isGroupChat",
    "serializeCommandScope",
    "parseInitData",
    "buildInitDataCheckString",
    "deriveInitDataSecret",
    "signInitData",
    "verifyInitData",
    "extractInitDataFromLaunchUrl",
    "createRequestId",
    "get_start_payload",
    "parse_command",
    "is_group_chat",
    "serialize_command_scope",
    "parse_init_data",
    "build_init_data_check_string",
    "derive_init_data_secret",
    "sign_init_data",
    "verify_init_data",
    "extract_init_data_from_launch_url",
    "create_request_id",
]
