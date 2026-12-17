# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Dispatcher with RiseOnly event validation and a bundled runtime.

Community-driven SDK by vemorr. Router traversal, DI, middleware, polling,
shutdown, FSM and Scenes are provided by the bundled runtime.
"""

from typing import Any, cast

from pydantic import ValidationError

from riseonly._vendor.engine import Bot as EngineBot
from riseonly._vendor.engine import Dispatcher as EngineDispatcher
from riseonly._vendor.engine.methods import TelegramMethod

from ..errors import RiseonlyError
from ..types import ErrorEvent, Update


class Dispatcher(EngineDispatcher):
    async def feed_update(self, bot: Any, update: Any, **kwargs: Any) -> Any:
        if not isinstance(update, Update) or update.bot is not bot:
            raw = (
                update.model_dump(mode="python", by_alias=True)
                if hasattr(update, "model_dump")
                else update
            )
            update = Update.model_validate(raw, context={"bot": bot})
        return await super().feed_update(cast(EngineBot, bot), update, **kwargs)

    async def _validate_update(self, bot: Any, update: Any, **kwargs: Any):
        try:
            return Update.model_validate(update, context={"bot": bot})
        except ValidationError as error:
            update_id = update.get("update_id") if isinstance(update, dict) else None
            if type(update_id) is int:
                await self.propagate_event(
                    update_type="error",
                    event=ErrorEvent(update=Update(update_id=update_id), exception=error),
                    **{"dispatcher": self, **self.workflow_data, **kwargs, "bot": bot},
                )
            return None

    @classmethod
    async def silent_call_request(cls, bot: Any, result: TelegramMethod[Any]) -> None:
        try:
            await bot(result)
        except RiseonlyError:
            from riseonly._vendor.engine import loggers

            loggers.event.exception("RiseOnly webhook response failed")
