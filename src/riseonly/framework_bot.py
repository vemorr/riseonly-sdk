# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Portfolio: https://vemorr.dev
"""Asynchronous Bot backed exclusively by the RiseOnly API.

Community-driven SDK created and maintained by vemorr: https://vemorr.dev
RiseOnly: @vemorr.
"""

from __future__ import annotations

import asyncio
import hashlib
from collections.abc import Sequence
from contextlib import asynccontextmanager
from types import TracebackType
from typing import Any, Self, TypeVar, cast

from pydantic import BaseModel, TypeAdapter

from riseonly._vendor.engine.client.session.middlewares.manager import RequestMiddlewareManager
from riseonly._vendor.engine.methods import TelegramMethod

from . import methods as _methods
from .client import ApiClient
from .client.default import Default, DefaultBotProperties
from .constants import SUPPORTED_METHODS
from .methods import METHOD_CLASSES
from .transport import AbortSignal, Fetch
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
from .types.models import (
    BotCommandInput,
    CommandScopeInput,
    MediaInput,
    ProfilePhotoInput,
    ReplyMarkupInput,
)
from .utils import serializeCommandScope
from .wire_types import Capabilities, ChatAction, UpdateType, UploadMediaType

ResultT = TypeVar("ResultT")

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

    async def close(self) -> None:
        await self.api.close()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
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
        base_url: str | None = None,
        fetch: Fetch | None = None,
        request_timeout_ms: int | float | None = None,
        use_compatible_endpoint: bool | None = None,
        baseUrl: str | None = None,
        requestTimeoutMs: int | float | None = None,
        useCompatibleEndpoint: bool | None = None,
    ) -> None:
        options = {
            key: value
            for key, value in {
                "base_url": base_url,
                "fetch": fetch,
                "request_timeout_ms": request_timeout_ms,
                "use_compatible_endpoint": use_compatible_endpoint,
                "baseUrl": baseUrl,
                "requestTimeoutMs": requestTimeoutMs,
                "useCompatibleEndpoint": useCompatibleEndpoint,
            }.items()
            if value is not None
        }
        self.api = ApiClient(token, cast(Any, options))
        self.token = self.api.token
        self.default = default or DefaultBotProperties()
        self.id = (
            bot_id
            if bot_id is not None
            else int.from_bytes(hashlib.sha256(self.token.encode()).digest()[:16], "big")
        )
        self.session = RiseonlySession(self.api)
        self._me_task: asyncio.Task[User] | None = None

    async def __aenter__(self) -> Self:
        await self.api.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.close()

    @asynccontextmanager
    async def context(self, auto_close: bool = True):
        try:
            yield self
        finally:
            if auto_close:
                await self.close()

    async def close(self) -> None:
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

    async def __call__(
        self, method: TelegramMethod[ResultT], request_timeout: float | None = None
    ) -> ResultT:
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
            if "scope" in payload and isinstance(payload["scope"], dict):
                scope = payload["scope"]
                payload["scope"] = serializeCommandScope(
                    {**scope, "chat_id": str(scope["chat_id"])} if "chat_id" in scope else scope
                )
            if name in {"sendMessage", "editMessageText"}:
                if (
                    "parse_mode" not in method.model_fields_set
                    and self.default.parse_mode is not None
                ):
                    payload.setdefault("parse_mode", self.default.parse_mode)
            if (
                name
                in {
                    "sendMessage",
                    "sendPhoto",
                    "sendVideo",
                    "sendDocument",
                    "sendAudio",
                    "sendVoice",
                    "sendAnimation",
                }
                and self.default.disable_notification is not None
            ):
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
        return cast(ResultT, await wrapped(cast(Any, self), method))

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

    async def get_capabilities(self, signal: AbortSignal | None = None) -> Capabilities:
        return cast(Capabilities, await self.api.getCapabilities(signal))

    async def get_me(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> User:
        """Call getMe; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.GetMe(
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def get_start_link(
        self,
        start_param: str | None = None,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> str:
        """Call getStartLink; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.GetStartLink(
                start_param=start_param,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def send_message(
        self,
        chat_id: str | int,
        text: str,
        *,
        parse_mode: str | Default | None = Default("parse_mode"),
        disable_notification: bool | None = None,
        reply_to_message_id: str | int | None = None,
        message_thread_id: str | int | None = None,
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> Message:
        """Call sendMessage; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SendMessage(
                chat_id=chat_id,
                text=text,
                parse_mode=parse_mode,
                disable_notification=disable_notification,
                reply_to_message_id=reply_to_message_id,
                message_thread_id=message_thread_id,
                reply_markup=reply_markup,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def send_photo(
        self,
        chat_id: str | int,
        photo: MediaInput,
        *,
        caption: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: str | int | None = None,
        message_thread_id: str | int | None = None,
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> Message:
        """Call sendPhoto; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SendPhoto(
                chat_id=chat_id,
                photo=photo,
                caption=caption,
                disable_notification=disable_notification,
                reply_to_message_id=reply_to_message_id,
                message_thread_id=message_thread_id,
                reply_markup=reply_markup,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def send_video(
        self,
        chat_id: str | int,
        video: MediaInput,
        *,
        caption: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: str | int | None = None,
        message_thread_id: str | int | None = None,
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> Message:
        """Call sendVideo; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SendVideo(
                chat_id=chat_id,
                video=video,
                caption=caption,
                disable_notification=disable_notification,
                reply_to_message_id=reply_to_message_id,
                message_thread_id=message_thread_id,
                reply_markup=reply_markup,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def send_document(
        self,
        chat_id: str | int,
        document: MediaInput,
        *,
        caption: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: str | int | None = None,
        message_thread_id: str | int | None = None,
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> Message:
        """Call sendDocument; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SendDocument(
                chat_id=chat_id,
                document=document,
                caption=caption,
                disable_notification=disable_notification,
                reply_to_message_id=reply_to_message_id,
                message_thread_id=message_thread_id,
                reply_markup=reply_markup,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def send_audio(
        self,
        chat_id: str | int,
        audio: MediaInput,
        *,
        caption: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: str | int | None = None,
        message_thread_id: str | int | None = None,
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> Message:
        """Call sendAudio; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SendAudio(
                chat_id=chat_id,
                audio=audio,
                caption=caption,
                disable_notification=disable_notification,
                reply_to_message_id=reply_to_message_id,
                message_thread_id=message_thread_id,
                reply_markup=reply_markup,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def send_voice(
        self,
        chat_id: str | int,
        voice: MediaInput,
        *,
        caption: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: str | int | None = None,
        message_thread_id: str | int | None = None,
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> Message:
        """Call sendVoice; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SendVoice(
                chat_id=chat_id,
                voice=voice,
                caption=caption,
                disable_notification=disable_notification,
                reply_to_message_id=reply_to_message_id,
                message_thread_id=message_thread_id,
                reply_markup=reply_markup,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def send_animation(
        self,
        chat_id: str | int,
        animation: MediaInput,
        *,
        caption: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: str | int | None = None,
        message_thread_id: str | int | None = None,
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> Message:
        """Call sendAnimation; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SendAnimation(
                chat_id=chat_id,
                animation=animation,
                caption=caption,
                disable_notification=disable_notification,
                reply_to_message_id=reply_to_message_id,
                message_thread_id=message_thread_id,
                reply_markup=reply_markup,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def upload_media(
        self,
        url: str,
        media_type: UploadMediaType,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> UploadedMedia:
        """Call uploadMedia; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.UploadMedia(
                url=url,
                media_type=media_type,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def edit_message_text(
        self,
        text: str,
        chat_id: str | int | None = None,
        message_id: str | int | None = None,
        inline_message_id: str | None = None,
        *,
        parse_mode: str | Default | None = Default("parse_mode"),
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> Message | bool:
        """Call editMessageText; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.EditMessageText(
                text=text,
                chat_id=chat_id,
                message_id=message_id,
                inline_message_id=inline_message_id,
                parse_mode=parse_mode,
                reply_markup=reply_markup,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def delete_message(
        self,
        chat_id: str | int,
        message_id: str | int,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call deleteMessage; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.DeleteMessage(
                chat_id=chat_id,
                message_id=message_id,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def send_chat_action(
        self,
        chat_id: str | int,
        action: ChatAction,
        *,
        status_text: str | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call sendChatAction; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SendChatAction(
                chat_id=chat_id,
                action=action,
                status_text=status_text,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def get_updates(
        self,
        offset: int | None = None,
        limit: int | None = None,
        timeout: int | None = None,
        allowed_updates: list[UpdateType] | None = None,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> list[Update]:
        """Call getUpdates; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.GetUpdates(
                offset=offset,
                limit=limit,
                timeout=timeout,
                allowed_updates=allowed_updates,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def set_webhook(
        self,
        url: str,
        *,
        secret_token: str | None = None,
        max_connections: int | None = None,
        allowed_updates: list[UpdateType] | None = None,
        drop_pending_updates: bool | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> SetWebhookResult:
        """Call setWebhook; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SetWebhook(
                url=url,
                secret_token=secret_token,
                max_connections=max_connections,
                allowed_updates=allowed_updates,
                drop_pending_updates=drop_pending_updates,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def delete_webhook(
        self,
        drop_pending_updates: bool | None = None,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call deleteWebhook; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.DeleteWebhook(
                drop_pending_updates=drop_pending_updates,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def get_webhook_info(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> WebhookInfo:
        """Call getWebhookInfo; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.GetWebhookInfo(
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def set_my_commands(
        self,
        commands: Sequence[BotCommandInput],
        scope: CommandScopeInput | None = None,
        language_code: str | None = None,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call setMyCommands; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SetMyCommands(
                commands=commands,
                scope=scope,
                language_code=language_code,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def get_my_commands(
        self,
        scope: CommandScopeInput | None = None,
        language_code: str | None = None,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> list[BotCommand]:
        """Call getMyCommands; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.GetMyCommands(
                scope=scope,
                language_code=language_code,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def delete_my_commands(
        self,
        scope: CommandScopeInput | None = None,
        language_code: str | None = None,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call deleteMyCommands; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.DeleteMyCommands(
                scope=scope,
                language_code=language_code,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def set_my_name(
        self,
        name: str,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call setMyName; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SetMyName(
                name=name,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def get_my_name(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> BotName:
        """Call getMyName; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.GetMyName(
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def set_my_description(
        self,
        description: str,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call setMyDescription; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SetMyDescription(
                description=description,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def get_my_description(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> BotDescription:
        """Call getMyDescription; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.GetMyDescription(
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def set_my_profile_photo(
        self,
        photo: ProfilePhotoInput,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call setMyProfilePhoto; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.SetMyProfilePhoto(
                photo=photo,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def remove_my_profile_photo(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call removeMyProfilePhoto; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.RemoveMyProfilePhoto(
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def answer_callback_query(
        self,
        callback_query_id: str,
        text: str | None = None,
        show_alert: bool | None = None,
        *,
        url: str | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> bool:
        """Call answerCallbackQuery; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.AnswerCallbackQuery(
                callback_query_id=callback_query_id,
                text=text,
                show_alert=show_alert,
                url=url,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )

    async def get_chat(
        self,
        chat_id: str | int,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> Chat:
        """Call getChat; request_timeout is in seconds, timeout_ms in milliseconds."""
        return await self(
            _methods.GetChat(
                chat_id=chat_id,
                requestId=requestId,
                request_id=request_id,
                signal=signal,
                timeoutMs=timeoutMs,
                timeout_ms=timeout_ms,
                request_timeout=request_timeout,
            )
        )
