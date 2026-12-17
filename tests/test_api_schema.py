"""Public API contract checks against the checked-in wire declarations."""

import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from riseonly import Bot, Response, Router, types, wire_types
from riseonly.client.default import DefaultBotProperties
from riseonly.constants import SUPPORTED_METHODS, UPDATE_TYPES
from riseonly.methods import METHOD_CLASSES, RiseonlyMethod, SendMessage

DECLARATIONS = (Path(__file__).parent / "reference/baseline.d.ts").read_text()
MODEL_NAMES = (
    "User Chat MediaVariant MediaFile MessageEntity WebAppInfo InlineKeyboardButton "
    "ReplyKeyboardButton InlineKeyboardMarkup ReplyKeyboardMarkup ReplyKeyboardRemove "
    "ForceReply WebAppData ForwardOrigin ReactionCount Message CallbackQuery ChatMember "
    "ChatMemberUpdated Update BotCommand WebhookInfo SetWebhookResult BotName BotDescription "
    "UploadedMedia MediaReference"
).split()


@pytest.mark.parametrize("name", MODEL_NAMES)
def test_response_model_fields_match_wire_declaration(name):
    body = re.search(r"interface " + name + r"\s*\{(.*?)\n\}", DECLARATIONS, re.S)[1]
    declared = set(re.findall(r"^    (\w+)\??:", body, re.M))
    fields = getattr(types, name).model_fields
    assert {field.alias or key for key, field in fields.items()} == declared


@pytest.mark.parametrize("name", SUPPORTED_METHODS)
def test_request_fields_match_wire_options(name):
    media = {"sendPhoto", "sendVideo", "sendAudio", "sendVoice", "sendDocument", "sendAnimation"}
    option_name = "SendMediaOptions" if name in media else name[0].upper() + name[1:] + "Options"
    wire = getattr(wire_types, option_name, None)
    declared = set(wire.__annotations__) if wire else set()
    declared -= {"requestId", "signal", "timeoutMs"}
    if name in media:
        declared.add(name[4:].lower())
    if name == "getStartLink":
        declared.add("start_param")
    assert set(METHOD_CLASSES[name].model_fields) - set(RiseonlyMethod.model_fields) == declared
    with pytest.raises(ValidationError):
        METHOD_CLASSES[name](unsupported_api_parameter=True)


def test_router_and_message_do_not_expose_unsupported_api():
    assert set(Router().observers) == set(UPDATE_TYPES) | {"error"}
    assert not hasattr(Router(), "poll")
    assert not hasattr(types.Message, "answer_poll")
    assert not hasattr(types.Message, "forward")
    assert not hasattr(types, "ReplyParameters")
    with pytest.raises(ValidationError):
        types.InlineKeyboardButton(text="Pay", pay=True)
    with pytest.raises(ValidationError):
        SendMessage(chat_id="c", text="x", reply_parameters={"message_id": "m"})


async def test_defaults_never_add_unsupported_chat_action_parameters():
    import json

    calls = []

    async def fetch(url, init):
        calls.append(json.loads(init["body"]))
        return Response.json({"ok": True, "result": True})

    async with Bot(
        "token", fetch=fetch, default=DefaultBotProperties(disable_notification=True)
    ) as bot:
        await bot.send_chat_action("c", "typing")
    assert calls == [{"chat_id": "c", "action": "typing"}]


async def test_unknown_request_and_media_fields_never_reach_transport():
    calls = []

    async def fetch(url, init):
        calls.append(url)
        return Response.json({"ok": True, "result": True})

    async with Bot("token", fetch=fetch) as bot:
        with pytest.raises(ValidationError):
            await bot.send_message("c", "x", protect_content=True)
        with pytest.raises(ValidationError):
            await bot.send_photo("c", {"url": "https://example.com/image", "unknown": "x"})
        with pytest.raises(ValidationError):
            await bot.set_my_commands(
                [], scope={"type": "chat_member", "chat_id": "c", "user_id": "u"}
            )
    assert calls == []


def test_formatting_and_keyboard_only_generate_supported_request_fields():
    from riseonly.methods import SendPhoto
    from riseonly.utils.formatting import Bold, Pre, Text
    from riseonly.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

    text = Text(Bold("Hello"), " ", Pre("world"))
    method = SendMessage(chat_id="c", **text.as_kwargs())
    assert method.text == "<b>Hello</b> <pre>world</pre>"
    caption = SendPhoto(chat_id="c", photo="https://example.com/image", **text.as_caption_kwargs())
    assert caption.caption == "Hello world"
    assert not hasattr(text, "as_poll_question_kwargs")
    inline = InlineKeyboardBuilder().button(text="OK", callback_data="ok").as_markup()
    assert inline.model_dump(exclude_none=True) == {
        "inline_keyboard": [[{"text": "OK", "callback_data": "ok"}]]
    }
    reply = (
        ReplyKeyboardBuilder()
        .button(text="Contact", request_contact=True)
        .as_markup(resize_keyboard=True)
    )
    assert reply.model_dump(exclude_none=True) == {
        "keyboard": [[{"text": "Contact", "request_contact": True}]],
        "resize_keyboard": True,
    }
