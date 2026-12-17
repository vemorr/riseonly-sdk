# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Portfolio: https://vemorr.dev
"""Awaitable RiseOnly API methods, using the built-in request protocol.

Community-driven SDK by vemorr. These methods always use the RiseOnly transport.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, ClassVar, Generic, TypeVar

from pydantic import ConfigDict

from riseonly._vendor.engine.client.default import Default
from riseonly._vendor.engine.methods import TelegramMethod

from ..transport import AbortSignal
from ..types import (
    BotCommand,
    ForceReply,
    InlineKeyboardMarkup,
    MediaReference,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from ..types.models import (
    BotCommandInput,
    BotCommandScopeAllGroupChats,
    BotCommandScopeAllPrivateChats,
    BotCommandScopeChat,
    BotCommandScopeDefault,
    BotDescription,
    BotName,
    Chat,
    CommandScopeInput,
    MediaInput,
    Message,
    ProfilePhotoInput,
    ProfilePhotoReference,
    ReplyMarkupInput,
    SetWebhookResult,
    Update,
    UploadedMedia,
    User,
    WebhookInfo,
)
from ..wire_types import ChatAction, UpdateType, UploadMediaType

if TYPE_CHECKING:
    from ..framework_bot import Bot

ResultT = TypeVar("ResultT")

CommandScope = (
    str
    | BotCommandScopeDefault
    | BotCommandScopeAllPrivateChats
    | BotCommandScopeAllGroupChats
    | BotCommandScopeChat
)


class RiseonlyMethod(TelegramMethod[ResultT], Generic[ResultT]):
    model_config = ConfigDict(extra="forbid")
    requestId: str | None = None
    request_id: str | None = None
    signal: AbortSignal | None = None
    timeoutMs: int | float | None = None
    timeout_ms: int | float | None = None
    request_timeout: int | float | None = None
    __returning__: ClassVar[Any] = Any
    __api_method__: ClassVar[str] = ""

    def __init__(self, **data: Any) -> None:
        super().__init__(**data)

    async def emit(self, bot: Bot) -> ResultT:  # type: ignore[override]
        return await bot(self)


class GetMe(RiseonlyMethod[User]):
    __api_method__ = "getMe"

    def __init__(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class GetStartLink(RiseonlyMethod[str]):
    __api_method__ = "getStartLink"
    start_param: str | None = None

    def __init__(
        self,
        *,
        start_param: str | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "start_param": start_param,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SendMessage(RiseonlyMethod[Message]):
    __api_method__ = "sendMessage"
    chat_id: str | int
    text: str
    parse_mode: str | Default | None = Default("parse_mode")
    disable_notification: bool | None = None
    reply_to_message_id: str | int | None = None
    message_thread_id: str | int | None = None
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply | None
    ) = None

    def __init__(
        self,
        *,
        chat_id: str | int,
        text: str,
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
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "text": text,
                "parse_mode": parse_mode,
                "disable_notification": disable_notification,
                "reply_to_message_id": reply_to_message_id,
                "message_thread_id": message_thread_id,
                "reply_markup": reply_markup,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SendPhoto(RiseonlyMethod[Message]):
    __api_method__ = "sendPhoto"
    chat_id: str | int
    photo: str | MediaReference
    caption: str | None = None
    disable_notification: bool | None = None
    reply_to_message_id: str | int | None = None
    message_thread_id: str | int | None = None
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply | None
    ) = None

    def __init__(
        self,
        *,
        chat_id: str | int,
        photo: MediaInput,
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
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "photo": photo,
                "caption": caption,
                "disable_notification": disable_notification,
                "reply_to_message_id": reply_to_message_id,
                "message_thread_id": message_thread_id,
                "reply_markup": reply_markup,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SendVideo(RiseonlyMethod[Message]):
    __api_method__ = "sendVideo"
    chat_id: str | int
    video: str | MediaReference
    caption: str | None = None
    disable_notification: bool | None = None
    reply_to_message_id: str | int | None = None
    message_thread_id: str | int | None = None
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply | None
    ) = None

    def __init__(
        self,
        *,
        chat_id: str | int,
        video: MediaInput,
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
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "video": video,
                "caption": caption,
                "disable_notification": disable_notification,
                "reply_to_message_id": reply_to_message_id,
                "message_thread_id": message_thread_id,
                "reply_markup": reply_markup,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SendDocument(RiseonlyMethod[Message]):
    __api_method__ = "sendDocument"
    chat_id: str | int
    document: str | MediaReference
    caption: str | None = None
    disable_notification: bool | None = None
    reply_to_message_id: str | int | None = None
    message_thread_id: str | int | None = None
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply | None
    ) = None

    def __init__(
        self,
        *,
        chat_id: str | int,
        document: MediaInput,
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
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "document": document,
                "caption": caption,
                "disable_notification": disable_notification,
                "reply_to_message_id": reply_to_message_id,
                "message_thread_id": message_thread_id,
                "reply_markup": reply_markup,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SendAudio(RiseonlyMethod[Message]):
    __api_method__ = "sendAudio"
    chat_id: str | int
    audio: str | MediaReference
    caption: str | None = None
    disable_notification: bool | None = None
    reply_to_message_id: str | int | None = None
    message_thread_id: str | int | None = None
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply | None
    ) = None

    def __init__(
        self,
        *,
        chat_id: str | int,
        audio: MediaInput,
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
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "audio": audio,
                "caption": caption,
                "disable_notification": disable_notification,
                "reply_to_message_id": reply_to_message_id,
                "message_thread_id": message_thread_id,
                "reply_markup": reply_markup,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SendVoice(RiseonlyMethod[Message]):
    __api_method__ = "sendVoice"
    chat_id: str | int
    voice: str | MediaReference
    caption: str | None = None
    disable_notification: bool | None = None
    reply_to_message_id: str | int | None = None
    message_thread_id: str | int | None = None
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply | None
    ) = None

    def __init__(
        self,
        *,
        chat_id: str | int,
        voice: MediaInput,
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
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "voice": voice,
                "caption": caption,
                "disable_notification": disable_notification,
                "reply_to_message_id": reply_to_message_id,
                "message_thread_id": message_thread_id,
                "reply_markup": reply_markup,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SendAnimation(RiseonlyMethod[Message]):
    __api_method__ = "sendAnimation"
    chat_id: str | int
    animation: str | MediaReference
    caption: str | None = None
    disable_notification: bool | None = None
    reply_to_message_id: str | int | None = None
    message_thread_id: str | int | None = None
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply | None
    ) = None

    def __init__(
        self,
        *,
        chat_id: str | int,
        animation: MediaInput,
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
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "animation": animation,
                "caption": caption,
                "disable_notification": disable_notification,
                "reply_to_message_id": reply_to_message_id,
                "message_thread_id": message_thread_id,
                "reply_markup": reply_markup,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class UploadMedia(RiseonlyMethod[UploadedMedia]):
    __api_method__ = "uploadMedia"
    url: str
    media_type: str

    def __init__(
        self,
        *,
        url: str,
        media_type: UploadMediaType,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "url": url,
                "media_type": media_type,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class EditMessageText(RiseonlyMethod[Message | bool]):
    __api_method__ = "editMessageText"
    text: str
    chat_id: str | int | None = None
    message_id: str | int | None = None
    inline_message_id: str | None = None
    parse_mode: str | Default | None = Default("parse_mode")
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply | None
    ) = None

    def __init__(
        self,
        *,
        text: str,
        chat_id: str | int | None = None,
        message_id: str | int | None = None,
        inline_message_id: str | None = None,
        parse_mode: str | Default | None = Default("parse_mode"),
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "text": text,
                "chat_id": chat_id,
                "message_id": message_id,
                "inline_message_id": inline_message_id,
                "parse_mode": parse_mode,
                "reply_markup": reply_markup,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class DeleteMessage(RiseonlyMethod[bool]):
    __api_method__ = "deleteMessage"
    chat_id: str | int
    message_id: str | int

    def __init__(
        self,
        *,
        chat_id: str | int,
        message_id: str | int,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "message_id": message_id,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SendChatAction(RiseonlyMethod[bool]):
    __api_method__ = "sendChatAction"
    chat_id: str | int
    action: str
    status_text: str | None = None

    def __init__(
        self,
        *,
        chat_id: str | int,
        action: ChatAction,
        status_text: str | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "action": action,
                "status_text": status_text,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class GetUpdates(RiseonlyMethod[list[Update]]):
    __api_method__ = "getUpdates"
    offset: int | None = None
    limit: int | None = None
    timeout: int | None = None
    allowed_updates: list[str] | None = None

    def __init__(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        timeout: int | None = None,
        allowed_updates: list[UpdateType] | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "offset": offset,
                "limit": limit,
                "timeout": timeout,
                "allowed_updates": allowed_updates,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SetWebhook(RiseonlyMethod[SetWebhookResult]):
    __api_method__ = "setWebhook"
    url: str
    secret_token: str | None = None
    max_connections: int | None = None
    allowed_updates: list[str] | None = None
    drop_pending_updates: bool | None = None

    def __init__(
        self,
        *,
        url: str,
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
    ) -> None:
        super().__init__(
            **{
                "url": url,
                "secret_token": secret_token,
                "max_connections": max_connections,
                "allowed_updates": allowed_updates,
                "drop_pending_updates": drop_pending_updates,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class DeleteWebhook(RiseonlyMethod[bool]):
    __api_method__ = "deleteWebhook"
    drop_pending_updates: bool | None = None

    def __init__(
        self,
        *,
        drop_pending_updates: bool | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "drop_pending_updates": drop_pending_updates,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class GetWebhookInfo(RiseonlyMethod[WebhookInfo]):
    __api_method__ = "getWebhookInfo"

    def __init__(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SetMyCommands(RiseonlyMethod[bool]):
    __api_method__ = "setMyCommands"
    commands: list[BotCommand]
    scope: CommandScope | None = None
    language_code: str | None = None

    def __init__(
        self,
        *,
        commands: Sequence[BotCommandInput],
        scope: CommandScopeInput | None = None,
        language_code: str | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "commands": commands,
                "scope": scope,
                "language_code": language_code,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class GetMyCommands(RiseonlyMethod[list[BotCommand]]):
    __api_method__ = "getMyCommands"
    scope: CommandScope | None = None
    language_code: str | None = None

    def __init__(
        self,
        *,
        scope: CommandScopeInput | None = None,
        language_code: str | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "scope": scope,
                "language_code": language_code,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class DeleteMyCommands(RiseonlyMethod[bool]):
    __api_method__ = "deleteMyCommands"
    scope: CommandScope | None = None
    language_code: str | None = None

    def __init__(
        self,
        *,
        scope: CommandScopeInput | None = None,
        language_code: str | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "scope": scope,
                "language_code": language_code,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SetMyName(RiseonlyMethod[bool]):
    __api_method__ = "setMyName"
    name: str

    def __init__(
        self,
        *,
        name: str,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "name": name,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class GetMyName(RiseonlyMethod[BotName]):
    __api_method__ = "getMyName"

    def __init__(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SetMyDescription(RiseonlyMethod[bool]):
    __api_method__ = "setMyDescription"
    description: str

    def __init__(
        self,
        *,
        description: str,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "description": description,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class GetMyDescription(RiseonlyMethod[BotDescription]):
    __api_method__ = "getMyDescription"

    def __init__(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class SetMyProfilePhoto(RiseonlyMethod[bool]):
    __api_method__ = "setMyProfilePhoto"
    photo: str | ProfilePhotoReference

    def __init__(
        self,
        *,
        photo: ProfilePhotoInput,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "photo": photo,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class RemoveMyProfilePhoto(RiseonlyMethod[bool]):
    __api_method__ = "removeMyProfilePhoto"

    def __init__(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class AnswerCallbackQuery(RiseonlyMethod[bool]):
    __api_method__ = "answerCallbackQuery"
    callback_query_id: str
    text: str | None = None
    show_alert: bool | None = None
    url: str | None = None

    def __init__(
        self,
        *,
        callback_query_id: str,
        text: str | None = None,
        show_alert: bool | None = None,
        url: str | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "callback_query_id": callback_query_id,
                "text": text,
                "show_alert": show_alert,
                "url": url,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


class GetChat(RiseonlyMethod[Chat]):
    __api_method__ = "getChat"
    chat_id: str | int

    def __init__(
        self,
        *,
        chat_id: str | int,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> None:
        super().__init__(
            **{
                "chat_id": chat_id,
                "requestId": requestId,
                "request_id": request_id,
                "signal": signal,
                "timeoutMs": timeoutMs,
                "timeout_ms": timeout_ms,
                "request_timeout": request_timeout,
            }
        )


METHOD_CLASSES = {
    "getMe": GetMe,
    "getStartLink": GetStartLink,
    "sendMessage": SendMessage,
    "sendPhoto": SendPhoto,
    "sendVideo": SendVideo,
    "sendDocument": SendDocument,
    "sendAudio": SendAudio,
    "sendVoice": SendVoice,
    "sendAnimation": SendAnimation,
    "uploadMedia": UploadMedia,
    "editMessageText": EditMessageText,
    "deleteMessage": DeleteMessage,
    "sendChatAction": SendChatAction,
    "getUpdates": GetUpdates,
    "setWebhook": SetWebhook,
    "deleteWebhook": DeleteWebhook,
    "getWebhookInfo": GetWebhookInfo,
    "setMyCommands": SetMyCommands,
    "getMyCommands": GetMyCommands,
    "deleteMyCommands": DeleteMyCommands,
    "setMyName": SetMyName,
    "getMyName": GetMyName,
    "setMyDescription": SetMyDescription,
    "getMyDescription": GetMyDescription,
    "setMyProfilePhoto": SetMyProfilePhoto,
    "removeMyProfilePhoto": RemoveMyProfilePhoto,
    "answerCallbackQuery": AnswerCallbackQuery,
    "getChat": GetChat,
}

__all__ = [
    "RiseonlyMethod",
    "GetMe",
    "GetStartLink",
    "SendMessage",
    "SendPhoto",
    "SendVideo",
    "SendDocument",
    "SendAudio",
    "SendVoice",
    "SendAnimation",
    "UploadMedia",
    "EditMessageText",
    "DeleteMessage",
    "SendChatAction",
    "GetUpdates",
    "SetWebhook",
    "DeleteWebhook",
    "GetWebhookInfo",
    "SetMyCommands",
    "GetMyCommands",
    "DeleteMyCommands",
    "SetMyName",
    "GetMyName",
    "SetMyDescription",
    "GetMyDescription",
    "SetMyProfilePhoto",
    "RemoveMyProfilePhoto",
    "AnswerCallbackQuery",
    "GetChat",
]
