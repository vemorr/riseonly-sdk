"""All 28 modern Bot wrappers retain the RiseOnly request protocol."""

import json

import pytest
from test_parity import API_CASES

from riseonly import SUPPORTED_METHODS, Bot, Response
from riseonly._support import snake_name
from riseonly.types import Message


@pytest.mark.parametrize("method", SUPPORTED_METHODS)
async def test_modern_method_wire_contract(method):
    calls = []
    message = {"message_id": "m", "date": 1, "chat": {"id": "c"}}
    results = {
        "getMe": {"id": "b", "is_bot": True, "first_name": "Bot"},
        "getStartLink": "riseonly://bot?start=opaque_123",
        "getChat": {"id": "c", "type": "private"},
        "getMyName": {"name": "Bot"},
        "getMyDescription": {"description": "D"},
        "getMyCommands": [],
        "getUpdates": [],
        "getWebhookInfo": {"url": "", "has_custom_certificate": False, "pending_update_count": 0},
        "setWebhook": {"url": "https://bot.test/hook", "enabled": True},
        "uploadMedia": {
            "file_id": "f",
            "file_url": "https://cdn.test/f",
            "media_type": "audio",
            "mime_type": "audio/mpeg",
            "file_size": 5,
        },
        **{
            key: message
            for key in (
                "sendMessage",
                "sendPhoto",
                "sendVideo",
                "sendDocument",
                "sendAudio",
                "sendVoice",
                "sendAnimation",
                "editMessageText",
            )
        },
    }

    async def fetch(url, init):
        calls.append((url, json.loads(init["body"]), init["headers"]))
        return Response.json({"ok": True, "result": results.get(method, True)})

    args = API_CASES[method]
    if method == "getStartLink":
        options = {"start_param": args[0]}
    elif method in (
        "sendPhoto",
        "sendVideo",
        "sendDocument",
        "sendAudio",
        "sendVoice",
        "sendAnimation",
    ):
        media = {key: value for key, value in args[0].items() if key not in {"ignored", "nested"}}
        options = {**args[1], method[4:].lower(): media}
    else:
        options = dict(args[0]) if args else {}
    async with Bot("t", fetch=fetch) as bot:
        result = await getattr(bot, snake_name(method))(**options)
    url, body, headers = calls[0]
    assert url == f"https://api.riseonly.net/api/bot/v1/{method}"
    assert "requestId" not in body and "timeoutMs" not in body
    if "scope" in options:
        scope = options["scope"]
        expected = (
            scope
            if isinstance(scope, str)
            else (f"chat:{scope['chat_id'].strip()}" if scope["type"] == "chat" else scope["type"])
        )
        assert body["scope"] == expected
    if "language_code" in options:
        assert body["language_code"] == options["language_code"]
    if "secret_token" in options:
        assert body["secret_token"] == options["secret_token"]
    if method in (
        "sendPhoto",
        "sendVideo",
        "sendDocument",
        "sendAudio",
        "sendVoice",
        "sendAnimation",
    ):
        assert "ignored" not in body[method[4:].lower()]
    if isinstance(results.get(method), dict) and "message_id" in results[method]:
        assert isinstance(result, Message)
