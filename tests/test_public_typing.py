"""Verify IDE-facing signatures and actual static error detection."""

import inspect
import subprocess
import sys
from pathlib import Path

import pytest

from riseonly import Bot
from riseonly._support import snake_name
from riseonly.methods import METHOD_CLASSES
from riseonly.types import CallbackQuery, Message


@pytest.mark.parametrize("api_name", METHOD_CLASSES)
def test_bot_and_request_have_explicit_typed_parameters(api_name):
    model = METHOD_CLASSES[api_name]
    for function in (getattr(Bot, snake_name(api_name)), model.__init__):
        signature = inspect.signature(function)
        assert set(signature.parameters) - {"self"} == set(model.model_fields)
        assert signature.return_annotation is not inspect.Signature.empty
        for name, parameter in signature.parameters.items():
            if name == "self":
                continue
            assert parameter.kind not in (parameter.VAR_KEYWORD, parameter.VAR_POSITIONAL)
            assert parameter.annotation not in (inspect.Parameter.empty, "Any")


@pytest.mark.parametrize(
    "function",
    [
        Message.answer,
        Message.reply,
        Message.edit_text,
        Message.delete,
        Message.answer_photo,
        Message.reply_photo,
        Message.answer_video,
        Message.reply_video,
        Message.answer_audio,
        Message.reply_audio,
        Message.answer_voice,
        Message.reply_voice,
        Message.answer_document,
        Message.reply_document,
        Message.answer_animation,
        Message.reply_animation,
        CallbackQuery.answer,
    ],
)
def test_shortcuts_have_explicit_parameters_and_request_return_type(function):
    signature = inspect.signature(function)
    assert signature.return_annotation not in (inspect.Signature.empty, "Any")
    for name, parameter in signature.parameters.items():
        if name != "self":
            assert parameter.kind != parameter.VAR_KEYWORD
            assert parameter.annotation not in (inspect.Parameter.empty, "Any")


def test_mypy_rejects_unknown_wrong_and_missing_arguments(tmp_path):
    source = """from riseonly import ApiClient, Bot
from riseonly.methods import SendMessage
from riseonly.types import Message

async def invalid(bot: Bot, message: Message) -> None:
    await bot.send_message("c", "x", parse_mdoe="HTML")
    await bot.send_message("c")
    await bot.send_chat_action("c", "invented_action")
    await message.answer("x", unsupported=True)
    SendMessage(chat_id="c")
    SendMessage(chat_id="c", text=123)
    client = ApiClient("token")
    await client.send_message(chat_id="c", text="x", parse_mdoe="HTML")
    await client.send_message(chat_id="c", text="x", disable_notification="wrong")
"""
    target = tmp_path / "consumer.py"
    target.write_text(source)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--follow-imports=silent",
            "--no-error-summary",
            str(target),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    errors = [line for line in result.stdout.splitlines() if ": error:" in line]
    assert len(errors) == 8, result.stdout + result.stderr
    assert all("[call-arg]" in line or "[arg-type]" in line for line in errors)
