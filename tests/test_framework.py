"""Integration tests for vemorr's community-driven RiseOnly library."""

import asyncio
import json

import aiohttp
import pytest
from aiohttp import web
from fakeredis.aioredis import FakeRedis
from pydantic import ValidationError

from riseonly import BaseMiddleware, Bot, Dispatcher, F, Response, Router
from riseonly._vendor import engine
from riseonly._vendor.engine.dispatcher.event.bases import UNHANDLED
from riseonly.client.default import DefaultBotProperties
from riseonly.filters import Command, CommandStart, ExceptionTypeFilter
from riseonly.filters.callback_data import CallbackData
from riseonly.fsm.context import FSMContext
from riseonly.fsm.scene import Scene, SceneRegistry, ScenesManager, on
from riseonly.fsm.state import State, StatesGroup
from riseonly.fsm.storage.base import DefaultKeyBuilder, StorageKey
from riseonly.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from riseonly.fsm.storage.redis import RedisStorage
from riseonly.fsm.strategy import FSMStrategy
from riseonly.methods import SendMessage
from riseonly.types import Message, Update
from riseonly.utils.keyboard import InlineKeyboardBuilder
from riseonly.webhook.aiohttp_server import SimpleRequestHandler, setup_application


def raw_update(text="hello", *, user="user-a", chat="chat-a", thread=None, number=1):
    message = {
        "message_id": f"m-{number}",
        "date": 1730000000,
        "chat": {"id": chat, "type": "group"},
        "from": {"id": user, "is_bot": False, "first_name": "User"},
        "text": text,
    }
    if thread is not None:
        message["message_thread_id"] = thread
    return {"update_id": number, "message": message}


@pytest.fixture
def transport():
    calls = []

    async def fetch(url, init):
        method = url.rsplit("/", 1)[-1]
        body = json.loads(init.get("body", "{}"))
        calls.append((method, body, init["headers"]))
        if method == "getMe":
            result = {"id": "bot-id", "is_bot": True, "first_name": "Bot", "username": "Mine"}
        elif method in ("sendMessage", "sendPhoto", "sendAudio", "editMessageText"):
            result = raw_update(body.get("text", ""), chat=body.get("chat_id", "chat-a"))["message"]
        elif method == "getUpdates":
            result = []
        else:
            result = True
        return Response.json({"ok": True, "result": result})

    return fetch, calls


async def test_native_engine_and_version():
    from riseonly._vendor.engine.fsm.context import FSMContext as NativeContext
    from riseonly._vendor.engine.fsm.state import State as NativeState

    assert engine.__version__ == "3.34.0"
    assert Router is engine.Router
    assert FSMContext is NativeContext and State is NativeState
    assert issubclass(Dispatcher, engine.Dispatcher)


async def test_nested_routers_magic_filters_di_first_match_and_middleware(transport):
    fetch, calls = transport
    dp = Dispatcher(service="injected")
    parent, child = Router(name="parent"), Router(name="child")
    order = []

    class Trace(BaseMiddleware):
        async def __call__(self, handler, event, data):
            order.append("before")
            data["extra"] = "middleware"
            result = await handler(event, data)
            order.append("after")
            return result

    parent.message.outer_middleware(Trace())
    parent.message.filter(F.chat.type == "group")

    @child.message(F.text.startswith("hello"))
    async def handle(message: Message, bot: Bot, service, extra):
        assert message.from_user.id == "user-a" and service == "injected" and extra == "middleware"
        assert message.bot is bot
        order.append("handled")
        return await message.reply("world")

    @child.message()
    async def fallback(message):
        order.append("fallback")

    parent.include_router(child)
    dp.include_router(parent)
    async with Bot("token", fetch=fetch) as bot:
        await dp.feed_raw_update(bot, raw_update(thread="topic-1"))
    assert order == ["before", "handled", "after"]
    assert calls[0][1] == {
        "chat_id": "chat-a",
        "text": "world",
        "reply_to_message_id": "m-1",
        "message_thread_id": "topic-1",
    }
    assert dp.resolve_used_update_types() == ["message"]
    with pytest.raises(RuntimeError):
        child.include_router(parent)
    await dp.fsm.close()


async def test_command_latest_username_resolution_and_defaults(transport):
    fetch, calls = transport
    dp = Dispatcher()
    seen = []

    @dp.message(Command("help", ignore_case=True))
    async def help_handler(message, command):
        seen.append(command.args)
        await message.answer("help")

    async with Bot("token", fetch=fetch, default=DefaultBotProperties(parse_mode="HTML")) as bot:
        await dp.feed_raw_update(bot, raw_update("/HELP@Mine arg"))
        await dp.feed_raw_update(bot, raw_update("/help@Other arg"))
        await dp.feed_raw_update(bot, raw_update("/help@Mine again"))
        await bot.send_message("chat-a", "plain", parse_mode=None)
    assert seen == ["arg", "again"]
    assert len([call for call in calls if call[0] == "getMe"]) == 1
    assert calls[1][1]["parse_mode"] == "HTML"
    assert "parse_mode" not in calls[-1][1]
    await dp.fsm.close()


class Form(StatesGroup):
    name = State()
    age = State()


@pytest.mark.parametrize("storage_kind", ["memory", "redis"])
async def test_fsm_full_conversation_and_clear(storage_kind, transport):
    fetch, calls = transport
    redis = FakeRedis()
    storage = (
        MemoryStorage()
        if storage_kind == "memory"
        else RedisStorage(redis, key_builder=DefaultKeyBuilder(with_bot_id=True, with_destiny=True))
    )
    dp = Dispatcher(storage=storage, events_isolation=SimpleEventIsolation())
    router = Router()

    @router.message(CommandStart())
    async def start(message: Message, state: FSMContext):
        await state.set_state(Form.name)
        await message.answer("name?")

    @router.message(Form.name, F.text)
    async def name(message: Message, state: FSMContext):
        await state.update_data(name=message.text)
        await state.set_state(Form.age)

    @router.message(Form.age, F.text.regexp(r"^\d+$"))
    async def age(message: Message, state: FSMContext):
        data = await state.get_data()
        await message.answer(f"{data['name']}:{message.text}")
        await state.clear()

    dp.include_router(router)
    async with Bot("token", fetch=fetch) as bot:
        await dp.feed_raw_update(bot, raw_update("/start"))
        ctx = dp.fsm.get_context(bot=bot, chat_id="chat-a", user_id="user-a")
        assert await ctx.get_state() == "Form:name"
        await dp.feed_raw_update(bot, raw_update("Alice"))
        assert await ctx.get_state() == "Form:age"
        assert await ctx.get_value("name") == "Alice"
        await dp.feed_raw_update(bot, raw_update("bad age"))
        assert await ctx.get_state() == "Form:age"
        await dp.feed_raw_update(bot, raw_update("24"))
        assert await ctx.get_state() is None and await ctx.get_data() == {}
    assert calls[-1][1]["text"] == "Alice:24"
    await dp.fsm.close()
    await redis.aclose()


@pytest.mark.parametrize(
    "strategy,same",
    [
        (FSMStrategy.USER_IN_CHAT, False),
        (FSMStrategy.CHAT, True),
        (FSMStrategy.GLOBAL_USER, False),
        (FSMStrategy.USER_IN_TOPIC, False),
        (FSMStrategy.CHAT_TOPIC, False),
    ],
)
async def test_fsm_scoping(strategy, same, transport):
    fetch, _ = transport
    dp = Dispatcher(fsm_strategy=strategy)
    records = []

    @dp.message()
    async def handle(message, state: FSMContext):
        records.append(await state.get_state())
        await state.set_state("visited")

    async with Bot("token", fetch=fetch) as bot:
        await dp.feed_raw_update(bot, raw_update(user="u1", thread="t1"))
        await dp.feed_raw_update(bot, raw_update(user="u2", thread="t2"))
    assert records == [None, "visited" if same else None]
    await dp.fsm.close()


async def test_fsm_isolation_serializes_concurrent_updates(transport):
    fetch, _ = transport
    dp = Dispatcher(events_isolation=SimpleEventIsolation())

    @dp.message()
    async def increment(message, state: FSMContext):
        n = (await state.get_data()).get("n", 0)
        await asyncio.sleep(0.001)
        await state.update_data(n=n + 1)

    async with Bot("token", fetch=fetch) as bot:
        await asyncio.gather(*(dp.feed_raw_update(bot, raw_update(number=n)) for n in range(12)))
        state = dp.fsm.get_context(bot=bot, chat_id="chat-a", user_id="user-a")
        assert await state.get_data() == {"n": 12}
    await dp.fsm.close()


async def test_callback_data_keyboard_shortcuts_and_error_handlers(transport):
    fetch, calls = transport
    dp = Dispatcher()

    class Choice(CallbackData, prefix="choice"):
        value: str

    @dp.callback_query(Choice.filter(F.value == "yes"))
    async def choice(query, callback_data: Choice):
        assert callback_data.value == "yes"
        await query.answer("accepted", show_alert=True)

    @dp.message(F.text == "fail")
    async def fail(message):
        raise ValueError("expected")

    errors = []

    @dp.errors(ExceptionTypeFilter(ValueError))
    async def error(event):
        errors.append(str(event.exception))

    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="Yes", callback_data=Choice(value="yes"))
    async with Bot("token", fetch=fetch) as bot:
        await bot.send_message("chat-a", "choose", reply_markup=keyboard.as_markup())
        await dp.feed_raw_update(
            bot,
            {
                "update_id": 2,
                "callback_query": {
                    "id": "q",
                    "from": {"id": "u", "is_bot": False, "first_name": "U"},
                    "data": Choice(value="yes").pack(),
                    "message": raw_update()["message"],
                },
            },
        )
        await dp.feed_raw_update(bot, raw_update("fail"))
    assert calls[0][1]["reply_markup"] == {
        "inline_keyboard": [[{"text": "Yes", "callback_data": "choice:yes"}]]
    }
    assert calls[1][1] == {"callback_query_id": "q", "text": "accepted", "show_alert": True}
    assert errors == ["expected"]
    await dp.fsm.close()


async def test_awaitable_requests_string_reply_id_and_validation(transport):
    fetch, calls = transport
    async with Bot("token", fetch=fetch) as bot:
        message = await bot(SendMessage(chat_id="c", text="text"))
        assert isinstance(message, Message) and message.bot is bot
        await bot.send_message(
            "c", "reply", reply_to_message_id="m-string"
        )
        await message.edit_text("edited")
        await message.delete()
        await message.reply_photo("https://cdn.test/image.jpg")
    assert calls[1][1]["reply_to_message_id"] == "m-string"
    assert calls[2][1]["message_id"] == "m-1"
    assert calls[-1][1]["photo"] == "https://cdn.test/image.jpg"
    with pytest.raises(TypeError):
        SendMessage(chat_id="c")


async def test_scene_entry_transition_and_exit(transport):
    fetch, calls = transport
    dp = Dispatcher()

    class NameScene(Scene, state="name_scene"):
        @on.message.enter()
        async def enter(self, message: Message):
            await message.answer("scene entered")

        @on.message(F.text == "done")
        async def done(self, message: Message):
            await self.wizard.exit()
            await message.answer("scene exited")

    registry = SceneRegistry(dp)
    registry.add(NameScene)

    @dp.message(Command("scene"))
    async def start_scene(message: Message, scenes: ScenesManager):
        await scenes.enter(NameScene)

    async with Bot("token", fetch=fetch) as bot:
        await dp.feed_raw_update(bot, raw_update("/scene"))
        ctx = dp.fsm.get_context(bot=bot, chat_id="chat-a", user_id="user-a")
        assert await ctx.get_state() == "name_scene"
        await dp.feed_raw_update(bot, raw_update("done"))
        assert await ctx.get_state() is None
    assert [c[1]["text"] for c in calls] == ["scene entered", "scene exited"]
    await dp.fsm.close()


@pytest.mark.parametrize("include_date", [True, False])
async def test_native_polling_lifecycle_concurrency_and_shutdown(include_date):
    calls, handled, lifecycle = [], [], []
    seen = asyncio.Event()
    gate = asyncio.Event()

    async def fetch(url, init):
        method = url.rsplit("/", 1)[-1]
        calls.append((method, json.loads(init.get("body", "{}"))))
        if method == "getMe":
            return Response.json(
                {"ok": True, "result": {"id": "b", "is_bot": True, "first_name": "Bot"}}
            )
        if len([c for c in calls if c[0] == "getUpdates"]) == 1:
            updates = [raw_update(number=i) for i in range(3)]
            if not include_date:
                for update in updates:
                    del update["message"]["date"]
            return Response.json({"ok": True, "result": updates})
        await gate.wait()
        return Response.json({"ok": True, "result": []})

    bot = Bot("token", fetch=fetch)
    dp = Dispatcher()

    @dp.startup()
    async def startup():
        lifecycle.append("start")

    @dp.shutdown()
    async def shutdown():
        lifecycle.append("stop")

    @dp.message()
    async def message(message):
        handled.append(message.message_id)
        if len(handled) == 3:
            seen.set()

    task = asyncio.create_task(
        dp.start_polling(
            bot, handle_signals=False, tasks_concurrency_limit=1, tasks_shutdown_timeout=1
        )
    )
    try:
        await asyncio.wait_for(seen.wait(), 2)
        await asyncio.wait_for(dp.stop_polling(), 2)
        await task
        assert handled == ["m-0", "m-1", "m-2"]
        assert lifecycle == ["start", "stop"]
        assert bot.api._closed
        assert calls[1][1]["allowed_updates"] == ["message"]
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await bot.close()


@pytest.mark.parametrize("background", [False, True])
async def test_webhook_native_syntax_and_riseonly_secret(background, transport):
    fetch, calls = transport
    bot, dp = Bot("token", fetch=fetch), Dispatcher()

    @dp.message()
    async def handler(message):
        return message.answer("webhook")

    app = web.Application(client_max_size=1024)
    webhook_handler = SimpleRequestHandler(
        dp, bot, secret_token="secret", handle_in_background=background
    )
    webhook_handler.register(app, path="/hook")
    setup_application(app, dp, bot=bot)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 0).start()
    url = f"http://127.0.0.1:{runner.addresses[0][1]}/hook"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                url, json=raw_update(), headers={"X-Telegram-Bot-Api-Secret-Token": "secret"}
            ) as response:
                assert response.status == 401
            async with session.post(
                url, json=raw_update(), headers={"X-Riseonly-Bot-Api-Secret-Token": "secret"}
            ) as response:
                assert response.status == 200
                assert await response.json() == {"ok": True}
            async with session.post(
                url, data="{bad", headers={"X-Riseonly-Bot-Api-Secret-Token": "secret"}
            ) as response:
                assert response.status == 400
    finally:
        await runner.cleanup()
    assert calls[0][1]["text"] == "webhook"
    assert bot.api._closed


async def test_disabled_fsm_unhandled_and_raw_error_validation(transport):
    fetch, _ = transport
    dp = Dispatcher(disable_fsm=True)
    async with Bot("t", fetch=fetch) as bot:
        assert await dp.feed_raw_update(bot, raw_update()) is UNHANDLED

        @dp.message()
        async def handler(message, **data):
            assert "state" not in data

        await dp.feed_raw_update(bot, raw_update())
    await dp.fsm.close()


def test_distinct_bot_namespaces_and_storage_key():
    first, second = Bot("token-1"), Bot("token-2")
    assert first.id != second.id
    assert first.id == Bot("token-1").id
    assert Bot("rotated-token", bot_id=first.id).id == first.id
    key = StorageKey(bot_id=first.id, chat_id="c", user_id="u", thread_id="t")
    assert DefaultKeyBuilder(with_bot_id=True).build(key, "state").endswith(":c:t:u:state")


async def test_request_middleware_timeout_and_idempotency(transport):
    fetch, calls = transport
    order = []
    async with Bot("token", fetch=fetch) as bot:

        @bot.session.middleware()
        async def trace(make_request, bot, method):
            order.append(method.__api_method__)
            return await make_request(bot, method)

        await bot.send_message("c", "hello", request_id="unique", request_timeout=1)
    assert order == ["sendMessage"]
    assert calls[0][2]["x-request-id"] == "unique"
    assert calls[0][1] == {"chat_id": "c", "text": "hello"}


async def test_caller_timeout_and_api_error_passthrough():
    from riseonly import RiseonlyError, RiseonlyTimeoutError

    async def pending(url, init):
        await asyncio.Event().wait()

    async with Bot("t", fetch=pending) as bot:
        with pytest.raises(RiseonlyTimeoutError):
            await bot.get_me(request_timeout=0.005)

    async def failure(url, init):
        return Response.json(
            {
                "ok": False,
                "error_code": 429,
                "description": "limited",
                "parameters": {"retry_after": 2},
            },
            status=429,
        )

    async with Bot("t", fetch=failure) as bot:
        with pytest.raises(RiseonlyError) as error:
            await bot.get_me()
        assert error.value.retry_after == 2


async def test_native_feed_webhook_update_and_rebinding(transport):
    fetch, calls = transport
    dp = Dispatcher()

    @dp.message()
    async def handle(message):
        return message.answer("bound")

    async with Bot("t", fetch=fetch) as bot:
        unbound = Update.model_validate(raw_update())
        result = await dp.feed_webhook_update(bot, unbound)
        assert isinstance(result, SendMessage)
        assert result.bot is bot
        await bot(result)
    assert calls[0][1]["text"] == "bound"
    await dp.fsm.close()


async def test_membership_filter_and_user_fsm(transport):
    from riseonly.filters import JOIN_TRANSITION, ChatMemberUpdatedFilter

    fetch, _ = transport
    dp = Dispatcher()
    seen = []

    @dp.my_chat_member(ChatMemberUpdatedFilter(JOIN_TRANSITION))
    async def added(event):
        seen.append(event.chat.id)

    @dp.message()
    async def handle(message, state: FSMContext):
        await state.set_state("anonymous")

    async with Bot("t", fetch=fetch) as bot:
        user = {"id": "bot-id", "is_bot": True, "first_name": "Bot"}
        await dp.feed_raw_update(
            bot,
            {
                "update_id": 1,
                "my_chat_member": {
                    "chat": {"id": "group", "type": "group"},
                    "from": user,
                    "date": 1,
                    "old_chat_member": {"user": user, "status": "left"},
                    "new_chat_member": {"user": user, "status": "member"},
                },
            },
        )
        raw = raw_update()
        await dp.feed_raw_update(bot, raw)
        ctx = dp.fsm.get_context(bot=bot, chat_id="chat-a", user_id="user-a")
        assert await ctx.get_state() == "anonymous"
    assert seen == ["group"]
    await dp.fsm.close()


async def test_native_command_scope_models(transport):
    from riseonly.types import BotCommand, BotCommandScopeChat

    fetch, calls = transport
    async with Bot("t", fetch=fetch) as bot:
        await bot.set_my_commands(
            [BotCommand(command="start", description="Start")],
            scope=BotCommandScopeChat(chat_id="group-id"),
            language_code="ru",
        )
    assert calls[0][1] == {
        "commands": [{"command": "start", "description": "Start"}],
        "scope": "chat:group-id",
        "language_code": "ru",
    }


@pytest.mark.parametrize("include_date", [False, True])
@pytest.mark.parametrize("event_type", ["message", "edited_message", "callback_query"])
async def test_missing_or_null_message_date_in_api_and_webhook(include_date, event_type):
    message = raw_update()["message"]
    if include_date:
        message["date"] = None
    else:
        del message["date"]
    message["reply_to_message"] = dict(message)
    event = message
    if event_type == "callback_query":
        event = {"id": "callback-1", "from": message["from"], "message": message, "data": "ok"}
    raw = {"update_id": 1, event_type: event}

    async def fetch(url, init):
        result = [raw] if url.endswith("/getUpdates") else message
        return Response.json({"ok": True, "result": result})

    dp = Dispatcher()
    seen = []

    async def handler(event):
        received = event.message if event_type == "callback_query" else event
        assert received.date is None
        assert received.reply_to_message.date is None
        sent = await received.answer("received")
        assert sent.date is None
        seen.append(received.message_id)

    getattr(dp, event_type).register(handler)
    try:
        async with Bot("token", fetch=fetch) as bot:
            updates = await bot.get_updates()
            await dp.feed_update(bot, updates[0])
            await dp.feed_raw_update(bot, raw)
        assert seen == ["m-1", "m-1"]
    finally:
        await dp.fsm.close()


def test_message_date_preserves_timestamp_validation_and_serialization():
    raw = raw_update()["message"]
    message = Message.model_validate(raw)
    assert message.date.timestamp() == raw["date"]
    assert message.model_dump()["date"] == raw["date"]
    with pytest.raises(ValidationError):
        Message.model_validate({**raw, "date": "invalid-date"})


@pytest.mark.parametrize("method", ["answer", "answer_video"])
@pytest.mark.parametrize("include_null_name", [False, True])
async def test_partial_via_bot_in_send_response_keeps_handler_running(method, include_null_name):
    partial_bot = {"id": "bot-reference", "is_bot": True}
    if include_null_name:
        partial_bot["first_name"] = None
    returned = raw_update()["message"]
    returned["via_bot"] = partial_bot
    returned["reply_to_message"] = dict(returned)
    calls, completed = [], []

    async def fetch(url, init):
        calls.append(url.rsplit("/", 1)[-1])
        return Response.json({"ok": True, "result": returned})

    dp = Dispatcher()

    @dp.message()
    async def handler(message: Message):
        argument = "hello" if method == "answer" else "https://example.com/video.mp4"
        sent = await getattr(message, method)(argument)
        assert sent.via_bot.id == "bot-reference"
        assert sent.via_bot.first_name is None
        assert sent.via_bot.full_name is None
        assert sent.reply_to_message.via_bot.first_name is None
        completed.append(sent.message_id)

    try:
        async with Bot("token", fetch=fetch) as bot:
            await dp.feed_raw_update(bot, raw_update())
        assert completed == ["m-1"]
        assert calls == ["sendMessage" if method == "answer" else "sendVideo"]
    finally:
        await dp.fsm.close()


def test_user_partial_name_does_not_relax_identity_validation():
    from riseonly.types import User
    from riseonly.wire_types import User as WireUser

    user = User(id="u", is_bot=False, first_name="Name")
    assert user.first_name == user.full_name == "Name"
    assert User(id="u", is_bot=False, name="Display").full_name == "Display"
    assert "first_name" in WireUser.__optional_keys__
    for raw in ({"is_bot": True}, {"id": "u"}, {"id": "u", "is_bot": True, "first_name": {}}):
        with pytest.raises(ValidationError):
            User.model_validate(raw)
