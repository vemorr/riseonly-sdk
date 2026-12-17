# RiseOnly SDK · Community-driven by vemorr

**Community-driven Python-библиотека для работы с RiseOnly Bot API, созданная и поддерживаемая vemorr.**
Независимый проект сообщества со встроенными Router, Dispatcher, middleware,
фильтрами, FSM и Scenes.

- Автор и maintainer: **vemorr**.
- RiseOnly: **@vemorr**.
- Портфолио: **[vemorr.dev](https://vemorr.dev)**.

Версия SDK: **1.0.4**. Python **3.11–3.15**.
Код маршрутизации, middleware и FSM включён в библиотеку.

## Установка

Из PyPI:

```bash
python -m pip install --upgrade riseonly-sdk
```

Из каталога проекта:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
```

Для Redis / MongoDB:

```bash
python -m pip install '.[redis]'
python -m pip install '.[mongo]'
```

Из собранного wheel:

```bash
python -m pip install dist/riseonly_sdk-1.0.4-py3-none-any.whl
```

Имя дистрибутива — `riseonly-sdk`; импорт — `riseonly`.

## Типизация и подсказки IDE

Методы `Bot`, shortcuts сообщений и конструкторы запросов имеют явные параметры
с типами. IDE показывает доступные аргументы; mypy проверяет их имена, значения
и тип результата после `await`. Поддерживаются объекты моделей и типизированные словари.

```python
from riseonly import Bot
from riseonly.types import Message

async def send(bot: Bot) -> Message:
    return await bot.send_message(
        chat_id="chat-id",
        text="<b>Привет</b>",
        parse_mode="HTML",
        disable_notification=True,
        reply_to_message_id="message-id",
        request_timeout=10,  # секунды; timeout_ms задаётся в миллисекундах
    )
```

## Быстрый старт

```python
import asyncio
import os

from riseonly import Bot, Dispatcher, F, Router
from riseonly.filters import CommandStart
from riseonly.types import Message

router = Router(name="main")


@router.message(CommandStart())
async def start(message: Message):
    await message.answer("Привет! Это community-driven RiseOnly SDK от vemorr.")


@router.message(F.text)
async def echo(message: Message):
    await message.reply(message.text)


async def main():
    dp = Dispatcher()
    dp.include_router(router)
    async with Bot(token=os.environ["RISEONLY_BOT_TOKEN"]) as bot:
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
```

`Dispatcher.start_polling(bot)` блокируется до остановки.
`dp.run_polling(bot)` — синхронная точка входа. Доступны multibot, `handle_as_tasks`,
`tasks_concurrency_limit`, `tasks_shutdown_timeout`, startup/shutdown, обработка сигналов
и `await dp.stop_polling()`. Обработчики, остановка и FSM выполняются встроенным движком библиотеки.
`Bot` отправляет запросы исключительно в RiseOnly через существующий `ApiClient`.

## Routers, фильтры и middleware

```python
from riseonly import Router, F, BaseMiddleware
from riseonly.filters import Command

root = Router(name="root")
admin = Router(name="admin")
root.include_router(admin)
dp.include_routers(root)


class ServicesMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        data["service"] = "my-service"
        return await handler(event, data)


admin.message.outer_middleware(ServicesMiddleware())
admin.message.filter(F.chat.type == "group")


@admin.message(Command("help", ignore_case=True))
async def help_handler(message, command, service):
    await message.answer(f"Аргументы: {command.args}; сервис: {service}")
```

Доступны `router.message`, `edited_message`, `callback_query`, `chat_member`,
`my_chat_member`, `errors`, `.register()`, `.filter()`, `.middleware()`,
`.outer_middleware()`, вложенные роутеры, flags и injection по именам аргументов.
`Command`, `CommandStart`, `StateFilter`, `MagicData`, `F`, `and_f`, `or_f`,
фильтры исключений и `CallbackData` входят в библиотеку.
Команда `@OtherBot` отбрасывается; username читается через кешируемый профиль RiseOnly.

Семантика отличается от legacy-слушателей: в Router побеждает первый подходящий
обработчик; дальнейшее распространение зависит от результата `UNHANDLED`/`SkipHandler`.

## FSM: State, StatesGroup, FSMContext

```python
from riseonly import Dispatcher, F, Router
from riseonly.filters import Command, CommandStart, StateFilter
from riseonly.fsm.context import FSMContext
from riseonly.fsm.state import State, StatesGroup
from riseonly.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from riseonly.types import Message

router = Router(name="form")


class Form(StatesGroup):
    name = State()
    age = State()


@router.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Отменено.")


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.set_state(Form.name)
    await message.answer("Как тебя зовут?")


@router.message(Form.name, F.text)
async def name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.age)
    await message.answer("Сколько тебе лет?")


@router.message(Form.age, F.text.regexp(r"^\d+$"))
async def age(message: Message, state: FSMContext):
    data = await state.get_data()
    await message.answer(f"{data['name']}, возраст: {message.text}")
    await state.clear()


@router.message(Form.age)
async def invalid_age(message: Message):
    await message.answer("Напиши возраст числом.")


dp = Dispatcher(storage=MemoryStorage(), events_isolation=SimpleEventIsolation())
dp.include_router(router)
```

Встроенная FSM предоставляет:

- `State`, вложенные `StatesGroup`, `StateFilter`, wildcard `"*"` и состояние `None`.
- `FSMContext.set_state/get_state`, `set_data/get_data`, `get_value`, `update_data`, `clear`.
- `FSMStrategy.USER_IN_CHAT`, `CHAT`, `GLOBAL_USER`, `USER_IN_TOPIC`, `CHAT_TOPIC`.
- `BaseStorage`, `StorageKey`, `DefaultKeyBuilder`, `BaseEventIsolation`.
- `MemoryStorage`, `DisabledEventIsolation`, `SimpleEventIsolation`.
- `RedisStorage`, `RedisEventIsolation`, TTL, кастомные key builders.
- `PyMongoStorage` и `MongoStorage` (база по умолчанию — `riseonly_fsm`).
- `FSMContextMiddleware`, `disable_fsm`, `fsm_key_on_sender_chat`.
- Scenes: `Scene`, `SceneRegistry`, `ScenesManager`, `SceneWizard`, `on`, история переходов.

По умолчанию используется `MemoryStorage` без event isolation.
Для последовательной обработки обновлений одного FSM-ключа передайте
`SimpleEventIsolation()` либо изоляцию выбранного storage. Память не переживает рестарт.

Контекст другого пользователя:

```python
state = dp.fsm.get_context(bot=bot, chat_id="chat-id", user_id="user-id")
await state.set_state(Form.name)
await state.update_data(source="manual")
```

### Redis

```python
from riseonly.fsm.storage.base import DefaultKeyBuilder
from riseonly.fsm.storage.redis import RedisStorage

storage = RedisStorage.from_url(
    "redis://localhost:6379/0",
    key_builder=DefaultKeyBuilder(with_bot_id=True, with_destiny=True),
    state_ttl=3600,
    data_ttl=3600,
)
dp = Dispatcher(storage=storage, events_isolation=storage.create_isolation())
```

`with_bot_id=True` разделяет ключи нескольких ботов; `with_destiny=True` позволяет хранить
историю Scenes. Для существующей базы MongoDB явно передайте её имя через `db_name`.
`bot.id` — стабильный локальный integer namespace, получаемый из хеша токена.
Фактический ID RiseOnly доступен как `(await bot.get_me()).id` и остаётся строкой.
Для сохранения FSM-ключей при смене токена задайте постоянный `Bot(..., bot_id=12345)`.

### Scenes

```python
from riseonly.fsm.scene import Scene, SceneRegistry, ScenesManager, on


class Greeting(Scene, state="greeting"):
    @on.message.enter()
    async def enter(self, message):
        await message.answer("Сцена открыта. Напиши done.")

    @on.message(F.text == "done")
    async def done(self, message):
        await self.wizard.exit()
        await message.answer("Сцена закрыта.")


registry = SceneRegistry(dp)
registry.add(Greeting)


@dp.message(Command("scene"))
async def open_scene(message, scenes: ScenesManager):
    await scenes.enter(Greeting)
```

## Сообщения, callback и клавиатуры

```python
from riseonly.filters.callback_data import CallbackData
from riseonly.utils.keyboard import InlineKeyboardBuilder


class Choice(CallbackData, prefix="choice"):
    value: str


keyboard = InlineKeyboardBuilder()
keyboard.button(text="Да", callback_data=Choice(value="yes"))
await bot.send_message(chat_id="chat-id", text="Выбрать?", reply_markup=keyboard.as_markup())


@router.callback_query(Choice.filter(F.value == "yes"))
async def chosen(query, callback_data: Choice):
    await query.answer("Принято", show_alert=True)
    if query.message:
        await query.message.edit_text("Выбрано: да")
```

`Message` поддерживает `.answer()`, `.reply()`, `.edit_text()`, `.delete()`,
`.answer_photo()` / `.reply_photo()` и пары для video/audio/voice/document/animation.
Ответы автоматически сохраняют topic; `.reply()` также передаёт ID исходного сообщения.
Методы возвращают awaitable request, который можно как `await`-ить, так и вернуть из
обработчика для отправки Dispatcher/webhook-адаптером.

```python
from riseonly.client.default import DefaultBotProperties
from riseonly.methods import SendMessage

bot = Bot("TOKEN", default=DefaultBotProperties(parse_mode="HTML"))
await bot(SendMessage(chat_id="chat-id", text="<b>Hello</b>"))
await bot.send_message("chat-id", "Reply", reply_to_message_id="message-id")
await bot.send_photo("chat-id", "https://example.com/image.jpg")
```

Для ответа используется параметр `reply_to_message_id`.
`DefaultBotProperties` применяет поддерживаемые RiseOnly параметры `parse_mode`
и `disable_notification`.
Медиа загружается по URL или передаётся по `file_id`; multipart `InputFile`
не заменяет протокол RiseOnly `uploadMedia(url, media_type)`.

Все 28 поддерживаемых методов RiseOnly Bot API доступны в `Bot` в snake_case, с порядком аргументов
`chat_id`, затем содержимое: например, `send_photo(chat_id, photo)`, `edit_message_text(text, chat_id=..., message_id=...)`.
`request_timeout` задаётся в секундах; низкоуровневые `timeoutMs` / `timeout_ms` — в миллисекундах.
Объектные ответы сохраняют строковые ID и дополнительные поля RiseOnly; `message.from_user`
соответствует JSON-полю `from`.

## Webhook

```python
from aiohttp import web
from riseonly.webhook.aiohttp_server import SimpleRequestHandler, setup_application

app = web.Application(client_max_size=1024 * 1024)
SimpleRequestHandler(
    dispatcher=dp,
    bot=bot,
    secret_token="shared-secret",
    handle_in_background=False,
).register(app, path="/hook")
setup_application(app, dp, bot=bot)
web.run_app(app, host="127.0.0.1", port=3000)
```

Публичный URL отдельно регистрируется через `await bot.set_webhook(url=..., secret_token=...)`.
Заголовок проверки — **`x-riseonly-bot-api-secret-token`**.
Возвращённый обработчиком API-метод отправляется в RiseOnly обычным запросом,
после чего сервер отвечает `{"ok": true}`.
`handle_in_background=True` отвечает сразу и обрабатывает update в фоновой задаче;
shutdown дожидается этих задач и закрывает клиента. `False` возвращает успешный ответ
после выполнения обработчика. Лимит тела задаётся `Application(client_max_size=...)`.

## Совместимость и структура

`Message.date` имеет значение `None`, если API не передал дату сообщения.
Если дата передана, она доступна как `datetime`.
`User.first_name` и `User.full_name` могут быть `None`: например, `via_bot`
в ответе на отправку сообщения может содержать только `id` и `is_bot`.

- `Bot`, `Dispatcher`, `Router`, `F`, объектные `types` — основной интерфейс библиотеки.
- `ApiClient` и `RiseonlyBot` сохраняют предыдущий API, camelCase и словарные ответы.
- Старые TypedDict-модели доступны в `riseonly.wire_types`.
- Доступны утилиты Mini App, подписи, start links, обработка ошибок и 28 методов Bot API.
- Транспорт допускает только методы, существующие в RiseOnly Bot API.

[Авторство](AUTHORS.md).

Готовые примеры: [polling](examples/polling_bot.py), [FSM](examples/fsm_bot.py),
[webhook](examples/webhook_bot.py), [Scenes](examples/scenes_bot.py).

## Разработка и проверка

```bash
python -m pip install -e '.[dev,redis]'
python -m pytest -q
python -m ruff check src tests scripts examples
python -m mypy src/riseonly examples tests/typing/public_api.py
python -m build
```

Тесты проверяют совместимость Bot API, реальные локальные HTTP-запросы,
Router/middleware/DI, FSM в памяти и на fakeredis, Scenes и shutdown polling/webhook.
Для JavaScript-проверок совместимости нужен Node.js 18+. Проверки MongoDB с реальным сервером
и обращения к живому RiseOnly API не выполнялись.

Community-driven SDK создан **vemorr**. Связь: RiseOnly **@vemorr** ·
**[vemorr.dev](https://vemorr.dev)**.
