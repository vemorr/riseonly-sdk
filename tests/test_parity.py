import re
import time
import typing
from pathlib import Path
from urllib.parse import urlencode

import pytest
from conftest import run_python

import riseonly
from riseonly import SUPPORTED_METHODS, buildInitDataCheckString, signInitData

API_CASES = {
    "getMe": [],
    "getStartLink": ["opaque_123"],
    "sendMessage": [
        {
            "chat_id": "c",
            "text": "Привет",
            "message_thread_id": "topic",
            "requestId": "id",
            "timeoutMs": 1000,
        }
    ],
    **{
        f"send{media.title()}": [
            {
                "url": "https://cdn.test/file",
                "file_name": "file",
                "duration": 1.2,
                "ignored": True,
                "nested": {},
            },
            {"chat_id": "c", "caption": "caption", "requestId": "id"},
        ]
        for media in ("photo", "video", "document", "audio", "voice", "animation")
    },
    "uploadMedia": [{"url": "https://cdn.test/file", "media_type": "audio"}],
    "editMessageText": [
        {"inline_message_id": "i", "text": "edited", "reply_markup": {"inline_keyboard": []}}
    ],
    "deleteMessage": [{"chat_id": "c", "message_id": "m"}],
    "sendChatAction": [{"chat_id": "c", "action": "typing", "status_text": "работает"}],
    "getUpdates": [{"offset": 10, "timeout": 90, "limit": 20, "allowed_updates": ["message"]}],
    "setWebhook": [
        {"url": "https://bot.test/hook", "secret_token": "secret", "drop_pending_updates": True}
    ],
    "deleteWebhook": [{"drop_pending_updates": False}],
    "getWebhookInfo": [],
    "setMyCommands": [
        {
            "commands": [{"command": "start", "description": "Start"}],
            "scope": {"type": "chat", "chat_id": " c "},
            "language_code": "ru",
        }
    ],
    "getMyCommands": [{"scope": {"type": "all_group_chats"}}],
    "deleteMyCommands": [{"scope": "chat_administrators:c"}],
    "setMyName": [{"name": "Bot"}],
    "getMyName": [],
    "setMyDescription": [{"description": "Description"}],
    "getMyDescription": [],
    "setMyProfilePhoto": [{"photo": {"url": "https://cdn.test/avatar"}}],
    "removeMyProfilePhoto": [],
    "answerCallbackQuery": [{"callback_query_id": "q", "text": "ok", "show_alert": True}],
    "getChat": [{"chat_id": "c"}],
}


@pytest.mark.parametrize("method", SUPPORTED_METHODS)
async def test_all_api_methods_match_reference(method, oracle):
    entry = {"kind": "client", "name": method, "args": API_CASES[method]}
    assert await run_python(entry) == oracle([entry])[0]


@pytest.mark.parametrize(
    "entry",
    [
        {"kind": "client", "name": "getMe", "options": {"useCompatibleEndpoint": True}},
        {"kind": "client", "name": "getStartLink"},
        {"kind": "client", "name": "getCapabilities", "response": {"methods": ["getMe"]}},
        {"kind": "client", "name": "getCapabilities", "response": {}},
        {"kind": "client", "name": "getCapabilities", "response": {"error": "down"}, "status": 503},
        {"kind": "client", "name": "request", "args": ["futureMethod", {"new": 1}]},
        {"kind": "client", "name": "sendPhoto", "args": [{"width": 10}, {"chat_id": "c"}]},
        {
            "kind": "client",
            "name": "reply",
            "args": [{"message_id": "m", "chat": {"id": "c"}, "message_thread_id": "t"}, "hello"],
        },
        {
            "kind": "client",
            "name": "reply",
            "args": [{"message_id": "m", "chat": {"id": "c"}}, "hello", {"chat_id": "other"}],
        },
        {"kind": "client", "name": "answer", "args": [{"id": "q"}]},
        {"kind": "client", "name": "answer", "args": [{"id": "q"}, "text", True]},
    ],
)
async def test_other_calls(entry, oracle):
    assert await run_python(entry) == oracle([entry])[0]


@pytest.mark.parametrize(
    "body,status",
    [
        ("<html>gateway</html>", 502),
        ("", 200),
        ("NaN", 200),
        ({"ok": True}, 200),
        ({"ok": 1, "result": 2}, 200),
        ([], 200),
        (None, 200),
        (
            {
                "ok": False,
                "error_code": 429,
                "description": "slow",
                "parameters": {"retry_after": 12},
            },
            429,
        ),
        ({"ok": False, "error_code": 401, "description": "invalid"}, 200),
        ({"message": "down"}, 503),
        ({"ok": False, "error_code": True, "description": "bad"}, 200),
    ],
)
async def test_response_errors(body, status, oracle):
    entry = {"kind": "client", "name": "getMe", "response": body, "status": status}
    assert await run_python(entry) == oracle([entry])[0]


@pytest.mark.parametrize(
    "name,args",
    [
        *(
            ("parseCommand", [text])
            for text in [
                None,
                "",
                "/start",
                " /Roll@DiceBot 2d6 ",
                "/note line one\nline two",
                "/",
                "/start@",
                "/st-art",
            ]
        ),
        *(
            ("getStartPayload", [{"text": text}])
            for text in [
                "/start",
                "/start@Bot ab_-12",
                "/START abc",
                "/start a b",
                "/start " + "a" * 65,
            ]
        ),
        *(
            ("isGroupChat", [chat])
            for chat in [None, {}, {"type": "GROUP"}, {"type": "supergroup"}, {"type": "private"}]
        ),
        *(
            ("serializeCommandScope", [scope])
            for scope in [
                "default",
                {"type": "chat", "chat_id": " c "},
                {"type": "chat", "chat_id": " "},
            ]
        ),
        ("serializeCommandScope", []),
        ("parseInitData", ["?a=one+two&a=last&empty=&bad=%FF"]),
        (
            "buildInitDataCheckString",
            [
                {
                    "user": "{}",
                    "auth_date": "1",
                    "hash": "ignored",
                    "expires_at": "2",
                    "A": "upper",
                    "a": "lower",
                }
            ],
        ),
        ("signInitData", ["token", 'auth_date=1\nuser={"id":"ю"}']),
        ("extractInitDataFromLaunchUrl", ["riseonly://bot#riseonlyInitData=a%3D1%26b%3D2"]),
        (
            "extractInitDataFromLaunchUrl",
            ["https://example.test/#riseonlyInitData=&riseonlyInitData=second"],
        ),
        ("extractInitDataFromLaunchUrl", ["https://example.test/"]),
    ],
)
async def test_helpers_match_reference(name, args, oracle):
    entry = {"kind": "utility", "name": name, "args": args}
    expected = oracle([entry])[0]
    actual = await run_python(entry)
    # JS undefined object members disappear during JSON serialization.
    if name == "parseCommand" and actual.get("result") and actual["result"]["target"] is None:
        actual["result"].pop("target")
    assert actual == expected


@pytest.mark.parametrize(
    "variation", ["valid", "expired", "order", "fraction", "missing", "bad", "upper"]
)
async def test_init_data_verification(variation, oracle):
    now = int(time.time() * 1000)
    fields = {"auth_date": str(now - 1000), "expires_at": str(now + 60000), "user": '{"id":"u"}'}
    if variation == "expired":
        fields.update(auth_date="1", expires_at="2")
    if variation == "order":
        fields["expires_at"] = fields["auth_date"]
    if variation == "fraction":
        fields["auth_date"] = "1.5"
    fields["hash"] = signInitData("token", buildInitDataCheckString(fields))
    if variation == "missing":
        fields.pop("hash")
    if variation == "bad":
        fields["hash"] = "0" * 64
    if variation == "upper":
        fields["hash"] = fields["hash"].upper()
    entry = {"kind": "utility", "name": "verifyInitData", "args": ["token", urlencode(fields)]}
    assert await run_python(entry) == oracle([entry])[0]


@pytest.mark.parametrize(
    "body,secret,headers,fail",
    [
        ({"update_id": 1}, None, {}, False),
        ({"update_id": 1}, "s", {}, False),
        ({"update_id": 1}, "s", {"X-Riseonly-Bot-Api-Secret-Token": ["s", "bad"]}, False),
        ({}, None, {}, False),
        (None, None, {}, False),
        ([], None, {}, False),
        ({"update_id": True}, None, {}, False),
        ({"update_id": 1}, None, {}, True),
    ],
)
async def test_webhook_matches_reference(body, secret, headers, fail, oracle):
    entry = {
        "kind": "webhook",
        "secret": secret,
        "request": {"headers": headers, "body": body},
        "fail": fail,
        "errorFail": True,
    }
    assert await run_python(entry) == oracle([entry])[0]


async def test_setup_matches_reference(oracle):
    commands = [{"command": "start", "description": "Start"}]
    entry = {
        "kind": "client",
        "name": "setup",
        "args": [
            {
                "name": "Bot",
                "description": "Desc",
                "profilePhoto": {"url": "https://cdn.test/a"},
                "commands": commands,
                "webhook": False,
                "commandSets": [
                    {
                        "scope": {"type": "chat", "chat_id": "c"},
                        "languageCode": "ru",
                        "commands": commands,
                    }
                ],
            }
        ],
        "responses": [
            {"ok": True, "result": value}
            for value in [
                {"name": "Bot"},
                {"description": "Desc"},
                {"avatar_url": "https://cdn.test/a"},
                commands,
                [],
                True,
                {"url": "https://old.test", "enabled": True},
                True,
            ]
        ],
    }
    assert await run_python(entry) == oracle([entry])[0]
    duplicate = {
        "kind": "client",
        "name": "setup",
        "args": [
            {
                "name": "untouched",
                "commands": [],
                "commandSets": [{"scope": "default", "commands": []}],
            }
        ],
    }
    assert await run_python(duplicate) == oracle([duplicate])[0]


def test_public_export_and_type_coverage(oracle):
    runtime = oracle([{"kind": "exports"}])[0]["result"]
    assert set(runtime) <= set(riseonly.__all__)
    declaration = (Path(__file__).parent / "reference/baseline.d.ts").read_text()
    exported = re.search(r"export \{(.+)\};", declaration)[1]
    for name in re.findall(r"\btype (\w+)", exported):
        assert hasattr(riseonly, name), name
    for name in riseonly.wire_types.__all__:
        obj = getattr(riseonly.wire_types, name)
        if hasattr(obj, "__required_keys__"):
            typing.get_type_hints(obj, vars(riseonly.wire_types), include_extras=True)
    assert riseonly.wire_types.Message.__required_keys__ == {"message_id", "chat"}
    assert "date" in riseonly.wire_types.Message.__optional_keys__
    assert riseonly.SendMessageOptions.__required_keys__ == {"chat_id", "text"}
    assert set(API_CASES) == set(SUPPORTED_METHODS)
