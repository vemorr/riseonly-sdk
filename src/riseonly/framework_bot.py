# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Asynchronous Bot backed exclusively by the RiseOnly API.

Community-driven SDK created and maintained by vemorr: https://vemorr.dev
RiseOnly: @vemorr. Telegram: @vemorr.
"""

from __future__ import annotations

import asyncio
import hashlib
from contextlib import asynccontextmanager
from typing import Any, cast

from pydantic import BaseModel, TypeAdapter

from riseonly._vendor.engine.client.default import Default, DefaultBotProperties
from riseonly._vendor.engine.client.session.middlewares.manager import RequestMiddlewareManager
from riseonly._vendor.engine.methods import TelegramMethod

from .client import ApiClient
from .constants import SUPPORTED_METHODS
from .methods import METHOD_CLASSES
from .types import (
    BotCommand,
    BotDescription,
    BotName,
    Chat,
    Message,
    SetWebhookResult,
    Update,
    UploadedMedia,
    User,
    WebhookInfo,
)
from .utils import serializeCommandScope

_RESULT_TYPES: dict[str, Any] = {
    "getMe": User,
    "getChat": Chat,
    "getUpdates": list[Update],
    "getMyCommands": list[BotCommand],
    "getMyName": BotName,
    "getMyDescription": BotDescription,
    "uploadMedia": UploadedMedia,
    "getWebhookInfo": WebhookInfo,
    "setWebhook": SetWebhookResult,
    **{
        name: Message
        for name in (
            "sendMessage",
            "sendPhoto",
            "sendVideo",
            "sendDocument",
            "sendAudio",
            "sendVoice",
            "sendAnimation",
            "editMessageText",
        )
    },
}
_RESULT_ADAPTERS: dict[str, TypeAdapter[Any]] = {
    name: TypeAdapter(model) for name, model in _RESULT_TYPES.items()
}


class RiseonlySession:
    """built-in session lifecycle and request-middleware interface."""

    def __init__(self, api: ApiClient):
        self.api = api
        self.middleware = RequestMiddlewareManager()

    @property
    def timeout(self) -> float:
        return self.api.requestTimeoutMs / 1000

    async def close(self):
        await self.api.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        await self.close()


class Bot:
    """Bot(token=...) with async calling conventions and RiseOnly string IDs.

    ``id`` is a stable local integer FSM namespace. Set ``bot_id`` explicitly to
    keep that namespace across token rotation. ``(await bot.get_me()).id`` is the
    actual RiseOnly account ID.
    """

    def __init__(
        self,
        token: str,
        *,
        default: DefaultBotProperties | None = None,
        bot_id: int | None = None,
        **options: Any,
    ):
        self.api = ApiClient(token, options)
        self.token = self.api.token
        self.default = default or DefaultBotProperties()
        self.id = (
            bot_id
            if bot_id is not None
            else int.from_bytes(hashlib.sha256(self.token.encode()).digest()[:16], "big")
        )
        self.session = RiseonlySession(self.api)
        self._me_task: asyncio.Task[User] | None = None

    async def __aenter__(self):
        await self.api.__aenter__()
        return self

    async def __aexit__(self, *_):
        await self.close()

    @asynccontextmanager
    async def context(self, auto_close: bool = True):
        try:
            yield self
        finally:
            if auto_close:
                await self.close()

    async def close(self):
        if self._me_task is not None:
            if not self._me_task.done():
                self._me_task.cancel()
            await asyncio.gather(self._me_task, return_exceptions=True)
        await self.session.close()

    def _serialize(self, value):
        if isinstance(value, Default):
            return self._serialize(getattr(self.default, value.name, None))
        if isinstance(value, BaseModel):
            value = value.model_dump(mode="python", by_alias=True, exclude_none=True)
        if isinstance(value, dict):
            return {
                key: result
                for key, item in value.items()
                if (result := self._serialize(item)) is not None
            }
        if isinstance(value, (list, tuple)):
            return [self._serialize(item) for item in value]
        return value

    async def __call__(self, method: TelegramMethod, request_timeout: float | None = None):
        if method.__api_method__ not in SUPPORTED_METHODS:
            raise ValueError(f"RiseOnly does not support method {method.__api_method__}")

        async def send(bot, method):
            name = method.__api_method__
            payload = self._serialize(method)
            timeout = payload.pop("request_timeout", request_timeout)
            request = {}
            if timeout is not None:
                request["timeoutMs"] = timeout * 1000
            for camel, snake in (("requestId", "request_id"), ("timeoutMs", "timeout_ms")):
                if camel in payload:
                    request[camel] = payload.pop(camel)
                if snake in payload:
                    request[camel] = payload.pop(snake)
            if "signal" in payload:
                request["signal"] = payload.pop("signal")
            if "reply_parameters" in payload:
                reply = payload.pop("reply_parameters")
                unsupported = set(reply) - {"message_id", "chat_id"}
                if unsupported or reply.get("chat_id", payload.get("chat_id")) != payload.get(
                    "chat_id"
                ):
                    raise ValueError(
                        "RiseOnly supports reply_parameters.message_id in the same chat only"
                    )
                payload.setdefault("reply_to_message_id", reply["message_id"])
            if "scope" in payload and isinstance(payload["scope"], dict):
                scope = payload["scope"]
                kind = scope["type"]
                if kind == "chat":
                    payload["scope"] = serializeCommandScope(
                        {**scope, "chat_id": str(scope.get("chat_id", ""))}
                    )
                else:
                    payload["scope"] = f"{kind}:{scope['chat_id']}" if "chat_id" in scope else kind
            if name in {"sendMessage", "editMessageText"}:
                if (
                    "parse_mode" not in method.model_fields_set
                    and self.default.parse_mode is not None
                ):
                    payload.setdefault("parse_mode", self.default.parse_mode)
            if name.startswith("send") and self.default.disable_notification is not None:
                payload.setdefault("disable_notification", self.default.disable_notification)
            media_fields = {
                "sendPhoto": "photo",
                "sendVideo": "video",
                "sendDocument": "document",
                "sendAudio": "audio",
                "sendVoice": "voice",
                "sendAnimation": "animation",
            }
            if name in media_fields:
                field = media_fields[name]
                media = payload[field]
                if isinstance(media, dict):
                    if not (media.get("file_id") or media.get("url")):
                        raise ValueError("media requires file_id or url")
                    payload[field] = {
                        key: value
                        for key, value in media.items()
                        if type(value) in (str, int, float)
                    }
            if name == "getUpdates" and "timeoutMs" not in request:
                request["timeoutMs"] = max(
                    self.api.requestTimeoutMs, payload.get("timeout", 0) * 1000 + 5000
                )
            result = await self.api.callMethod(name, payload, request)
            adapter = _RESULT_ADAPTERS.get(name)
            if adapter is None or (name == "editMessageText" and isinstance(result, bool)):
                return result
            return adapter.validate_python(result, context={"bot": self})

        wrapped = self.session.middleware.wrap_middlewares(send)
        return await wrapped(cast(Any, self), method)

    async def _call(self, name, payload):
        return await self(METHOD_CLASSES[name](**payload))

    async def me(self) -> User:
        if self._me_task is None:
            self._me_task = asyncio.create_task(self.get_me())
        task = self._me_task
        try:
            return await asyncio.shield(task)
        except Exception:
            if self._me_task is task:
                self._me_task = None
            raise

    async def usernames(self) -> list[str]:
        user = await self.me()
        names = list(getattr(user, "active_usernames", None) or [])
        if user.username and user.username not in names:
            names.insert(0, user.username)
        return names

    async def get_capabilities(self, signal=None):
        return await self.api.getCapabilities(signal)

    async def get_me(self, **kwargs: Any) -> User:
        return await self._call("getMe", {**kwargs})

    async def get_start_link(self, start_param: str | None = None, **kwargs: Any) -> str:
        return await self._call("getStartLink", {"start_param": start_param, **kwargs})

    async def send_message(self, chat_id: str | int, text: str, **kwargs: Any) -> Message:
        return await self._call("sendMessage", {"chat_id": chat_id, "text": text, **kwargs})

    async def send_photo(self, chat_id: str | int, photo: Any, **kwargs: Any) -> Message:
        return await self._call("sendPhoto", {"chat_id": chat_id, "photo": photo, **kwargs})

    async def send_video(self, chat_id: str | int, video: Any, **kwargs: Any) -> Message:
        return await self._call("sendVideo", {"chat_id": chat_id, "video": video, **kwargs})

    async def send_document(self, chat_id: str | int, document: Any, **kwargs: Any) -> Message:
        return await self._call(
            "sendDocument", {"chat_id": chat_id, "document": document, **kwargs}
        )

    async def send_audio(self, chat_id: str | int, audio: Any, **kwargs: Any) -> Message:
        return await self._call("sendAudio", {"chat_id": chat_id, "audio": audio, **kwargs})

    async def send_voice(self, chat_id: str | int, voice: Any, **kwargs: Any) -> Message:
        return await self._call("sendVoice", {"chat_id": chat_id, "voice": voice, **kwargs})

    async def send_animation(self, chat_id: str | int, animation: Any, **kwargs: Any) -> Message:
        return await self._call(
            "sendAnimation", {"chat_id": chat_id, "animation": animation, **kwargs}
        )

    async def upload_media(self, url: str, media_type: str, **kwargs: Any) -> UploadedMedia:
        return await self._call("uploadMedia", {"url": url, "media_type": media_type, **kwargs})

    async def edit_message_text(
        self,
        text: str,
        chat_id: str | int | None = None,
        message_id: str | int | None = None,
        inline_message_id: str | None = None,
        **kwargs: Any,
    ) -> Message | bool:
        return await self._call(
            "editMessageText",
            {
                "text": text,
                "chat_id": chat_id,
                "message_id": message_id,
                "inline_message_id": inline_message_id,
                **kwargs,
            },
        )

    async def delete_message(
        self, chat_id: str | int, message_id: str | int, **kwargs: Any
    ) -> bool:
        return await self._call(
            "deleteMessage", {"chat_id": chat_id, "message_id": message_id, **kwargs}
        )

    async def send_chat_action(self, chat_id: str | int, action: str, **kwargs: Any) -> bool:
        return await self._call("sendChatAction", {"chat_id": chat_id, "action": action, **kwargs})

    async def get_updates(
        self,
        offset: int | None = None,
        limit: int | None = None,
        timeout: int | None = None,
        allowed_updates: list[str] | None = None,
        **kwargs: Any,
    ) -> list[Update]:
        return await self._call(
            "getUpdates",
            {
                "offset": offset,
                "limit": limit,
                "timeout": timeout,
                "allowed_updates": allowed_updates,
                **kwargs,
            },
        )

    async def set_webhook(self, url: str, **kwargs: Any) -> SetWebhookResult:
        return await self._call("setWebhook", {"url": url, **kwargs})

    async def delete_webhook(self, drop_pending_updates: bool | None = None, **kwargs: Any) -> bool:
        return await self._call(
            "deleteWebhook", {"drop_pending_updates": drop_pending_updates, **kwargs}
        )

    async def get_webhook_info(self, **kwargs: Any) -> WebhookInfo:
        return await self._call("getWebhookInfo", {**kwargs})

    async def set_my_commands(
        self,
        commands: list[BotCommand | dict],
        scope: Any = None,
        language_code: str | None = None,
        **kwargs: Any,
    ) -> bool:
        return await self._call(
            "setMyCommands",
            {"commands": commands, "scope": scope, "language_code": language_code, **kwargs},
        )

    async def get_my_commands(
        self, scope: Any = None, language_code: str | None = None, **kwargs: Any
    ) -> list[BotCommand]:
        return await self._call(
            "getMyCommands", {"scope": scope, "language_code": language_code, **kwargs}
        )

    async def delete_my_commands(
        self, scope: Any = None, language_code: str | None = None, **kwargs: Any
    ) -> bool:
        return await self._call(
            "deleteMyCommands", {"scope": scope, "language_code": language_code, **kwargs}
        )

    async def set_my_name(self, name: str, **kwargs: Any) -> bool:
        return await self._call("setMyName", {"name": name, **kwargs})

    async def get_my_name(self, **kwargs: Any) -> BotName:
        return await self._call("getMyName", {**kwargs})

    async def set_my_description(self, description: str, **kwargs: Any) -> bool:
        return await self._call("setMyDescription", {"description": description, **kwargs})

    async def get_my_description(self, **kwargs: Any) -> BotDescription:
        return await self._call("getMyDescription", {**kwargs})

    async def set_my_profile_photo(self, photo: Any, **kwargs: Any) -> bool:
        return await self._call("setMyProfilePhoto", {"photo": photo, **kwargs})

    async def remove_my_profile_photo(self, **kwargs: Any) -> bool:
        return await self._call("removeMyProfilePhoto", {**kwargs})

    async def answer_callback_query(
        self,
        callback_query_id: str,
        text: str | None = None,
        show_alert: bool | None = None,
        **kwargs: Any,
    ) -> bool:
        return await self._call(
            "answerCallbackQuery",
            {
                "callback_query_id": callback_query_id,
                "text": text,
                "show_alert": show_alert,
                **kwargs,
            },
        )

    async def get_chat(self, chat_id: str | int, **kwargs: Any) -> Chat:
        return await self._call("getChat", {"chat_id": chat_id, **kwargs})
