# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Community-driven RiseOnly SDK by vemorr. RiseOnly/Telegram: @vemorr.
Portfolio: https://vemorr.dev. Run with RISEONLY_BOT_TOKEN set.
"""

import asyncio
import logging
import os

from riseonly import Bot, Dispatcher, F
from riseonly.filters import Command
from riseonly.fsm.scene import Scene, SceneRegistry, ScenesManager, on
from riseonly.fsm.storage.memory import SimpleEventIsolation
from riseonly.types import Message


class Greeting(Scene, state="greeting"):
    @on.message.enter()
    async def enter(self, message: Message):
        await message.answer("Сцена открыта. Напиши done для выхода.")

    @on.message(F.text == "done")
    async def done(self, message: Message):
        await self.wizard.exit()
        await message.answer("Сцена закрыта.")


async def main():
    dp = Dispatcher(events_isolation=SimpleEventIsolation())
    registry = SceneRegistry(dp)
    registry.add(Greeting)

    @dp.message(Command("scene"))
    async def start_scene(message: Message, scenes: ScenesManager):
        await scenes.enter(Greeting)

    async with Bot(os.environ["RISEONLY_BOT_TOKEN"]) as bot:
        await dp.start_polling(bot, tasks_shutdown_timeout=10)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
