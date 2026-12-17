"""Static consumer checks: inferred returns must not silently become Any."""

from typing import assert_type

from riseonly import Bot, Dispatcher
from riseonly.client.default import DefaultBotProperties
from riseonly.methods import GetMe, SendMessage
from riseonly.types import BotCommand, CallbackQuery, Message, Update, User


async def use_api(message: Message, callback: CallbackQuery) -> None:
    async with Bot("token", default=DefaultBotProperties(parse_mode="HTML")) as bot:
        assert_type(bot, Bot)
        assert_type(await bot.get_me(), User)
        assert_type(await bot(GetMe()), User)
        assert_type(await bot(SendMessage(chat_id="c", text="hello")), Message)
        assert_type(await bot.get_updates(allowed_updates=["message"]), list[Update])
        assert_type(await bot.send_message("c", "hello", disable_notification=True), Message)
        assert_type(await message.answer("hello", parse_mode=None), Message)
        assert_type(await message.reply_photo({"url": "https://example.com/image"}), Message)
        assert_type(await message.edit_text("edited"), Message | bool)
        assert_type(await message.delete(), bool)
        assert_type(await callback.answer("OK", show_alert=True), bool)
        assert_type(message.bot, Bot | None)
        commands: list[BotCommand] = [BotCommand(command="start", description="Start")]
        await bot.set_my_commands(commands, scope={"type": "chat", "chat_id": "c"})
        await bot.send_message(
            "c",
            "choose",
            reply_markup={"inline_keyboard": [[{"text": "OK", "callback_data": "ok"}]]},
        )
        await bot.send_chat_action("c", "typing", status_text="Working")
        await Dispatcher().start_polling(bot)


async def use_dictionary_client() -> None:
    from riseonly import ApiClient, RiseonlyBot, wire_types

    async with ApiClient("token") as client:
        assert_type(client, ApiClient)
        assert_type(await client.get_me(), wire_types.User)
        assert_type(
            await client.send_message(chat_id="c", text="hello", parse_mode="HTML"),
            wire_types.Message,
        )
        assert_type(
            await client.send_message({"chat_id": "c", "text": "hello"}), wire_types.Message
        )
    async with RiseonlyBot("token", polling=False) as legacy_bot:
        assert_type(legacy_bot, RiseonlyBot)
        assert_type(await legacy_bot.send_message(chat_id="c", text="hello"), wire_types.Message)
