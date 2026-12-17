# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Asynchronous aiohttp webhook integration for vemorr's community SDK."""

import asyncio
import logging
from typing import Any

from aiohttp import web
from pydantic import ValidationError

from riseonly._vendor.engine.methods import TelegramMethod
from riseonly._vendor.engine.webhook.aiohttp_server import setup_application as setup_application

from .._support import loads
from ..types import Update
from .helpers import verifyWebhookSecret

logger = logging.getLogger(__name__)


class SimpleRequestHandler:
    def __init__(
        self,
        dispatcher,
        bot,
        handle_in_background: bool = True,
        secret_token: str | None = None,
        **data: Any,
    ):
        self.dispatcher = dispatcher
        self.bot = bot
        self.handle_in_background = handle_in_background
        self.secret_token = secret_token
        self.data = data
        self._tasks: set[asyncio.Task] = set()

    def register(self, app: web.Application, /, path: str, **kwargs):
        app.router.add_post(path, self.handle, **kwargs)
        app.on_shutdown.append(self._close)

    async def _close(self, app):
        await self.close()

    async def close(self):
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        await self.bot.close()

    async def resolve_bot(self, request):
        return self.bot

    def verify_secret(self, secret_token, bot):
        from ..constants import WEBHOOK_SECRET_HEADER

        return verifyWebhookSecret({WEBHOOK_SECRET_HEADER: secret_token}, self.secret_token)

    async def _process(self, bot, update):
        result = await self.dispatcher.feed_update(bot, update, **self.data)
        if isinstance(result, TelegramMethod):
            await bot(result)

    def _done(self, task):
        self._tasks.discard(task)
        if not task.cancelled() and (error := task.exception()) is not None:
            logger.error("RiseOnly background webhook failed", exc_info=error)

    async def handle(self, request: web.Request):
        from ..constants import WEBHOOK_SECRET_HEADER

        bot = await self.resolve_bot(request)
        if not self.verify_secret(request.headers.get(WEBHOOK_SECRET_HEADER, ""), bot):
            return web.json_response({"ok": False}, status=401)
        try:
            raw = loads((await request.read()).decode("utf-8"))
            update = Update.model_validate(raw, context={"bot": bot})
        except (ValueError, UnicodeError, ValidationError):
            return web.json_response({"ok": False}, status=400)
        if self.handle_in_background:
            task = asyncio.create_task(self._process(bot, update))
            self._tasks.add(task)
            task.add_done_callback(self._done)
        else:
            await self._process(bot, update)
        return web.json_response({"ok": True})

    __call__ = handle


__all__ = ["SimpleRequestHandler", "setup_application"]
