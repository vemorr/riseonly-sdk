# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Community-driven RiseOnly SDK by vemorr. RiseOnly/Telegram: @vemorr.
Portfolio: https://vemorr.dev. Run with RISEONLY_BOT_TOKEN set.
"""

import asyncio
import logging
import os

from riseonly import Bot, Dispatcher, F, Router
from riseonly.filters import Command, CommandStart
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
    await message.answer("Анкета отменена. /start — начать заново.")


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Form.name)
    await message.answer("Как тебя зовут? /cancel — отменить.")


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


async def main():
    dp = Dispatcher(storage=MemoryStorage(), events_isolation=SimpleEventIsolation())
    dp.include_router(router)
    async with Bot(os.environ["RISEONLY_BOT_TOKEN"]) as bot:
        await dp.start_polling(bot, tasks_shutdown_timeout=10)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
