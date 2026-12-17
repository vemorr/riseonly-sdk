# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Community-driven RiseOnly SDK by vemorr. RiseOnly/Telegram: @vemorr.
Portfolio: https://vemorr.dev. Run with RISEONLY_BOT_TOKEN set.
"""

import asyncio
import logging
import os

from riseonly import Bot, Dispatcher, F, Router
from riseonly.filters import CommandStart
from riseonly.types import Message

router = Router(name="main")


@router.message(CommandStart())
async def start(message: Message):
    await message.answer("Привет! Community-driven RiseOnly SDK от vemorr.")


@router.message(F.text)
async def echo(message: Message):
    await message.reply(message.text or "")


async def main():
    dp = Dispatcher()
    dp.include_router(router)
    async with Bot(token=os.environ["RISEONLY_BOT_TOKEN"]) as bot:
        await dp.start_polling(bot, tasks_shutdown_timeout=10)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
