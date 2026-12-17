# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Community-driven RiseOnly SDK by vemorr. RiseOnly/Telegram: @vemorr.
Portfolio: https://vemorr.dev. Set RISEONLY_BOT_TOKEN, RISEONLY_WEBHOOK_SECRET,
RISEONLY_WEBHOOK_URL (public HTTPS URL ending in /hook), optional PORT.
"""

import logging
import os

from aiohttp import web

from riseonly import Bot, Dispatcher, Router
from riseonly.filters import CommandStart
from riseonly.types import Message
from riseonly.webhook.aiohttp_server import SimpleRequestHandler, setup_application

router = Router(name="webhook")


@router.message(CommandStart())
async def start(message: Message):
    await message.answer("Webhook работает. Community-driven SDK от vemorr.")


def make_app():
    bot = Bot(os.environ["RISEONLY_BOT_TOKEN"])
    secret = os.environ["RISEONLY_WEBHOOK_SECRET"]
    dp = Dispatcher()
    dp.include_router(router)

    @dp.startup()
    async def register_webhook(bot: Bot):
        await bot.set_webhook(url=os.environ["RISEONLY_WEBHOOK_URL"], secret_token=secret)

    app = web.Application(client_max_size=1024 * 1024)
    SimpleRequestHandler(dp, bot, secret_token=secret, handle_in_background=False).register(
        app, path="/hook"
    )
    setup_application(app, dp, bot=bot)
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    web.run_app(make_app(), host="0.0.0.0", port=int(os.getenv("PORT", "3000")))
