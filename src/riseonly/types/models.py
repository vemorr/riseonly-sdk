# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Portfolio: https://vemorr.dev
"""RiseOnly wire models with routing helpers and supported message shortcuts."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal, cast

from pydantic import ConfigDict, Field

from riseonly._vendor.engine.client.default import Default
from riseonly._vendor.engine.types import TelegramObject
from riseonly._vendor.engine.types.custom import DateTime
from riseonly._vendor.engine.types.update import UpdateTypeLookupError

from .. import wire_types as wire
from ..constants import UPDATE_TYPES
from ..transport import AbortSignal
from ..wire_types import UpdateType

if TYPE_CHECKING:
    from ..methods import (
        AnswerCallbackQuery,
        DeleteMessage,
        EditMessageText,
        RiseonlyMethod,
        SendAnimation,
        SendAudio,
        SendDocument,
        SendMessage,
        SendPhoto,
        SendVideo,
        SendVoice,
    )


class User(TelegramObject):
    id: str | int
    is_bot: bool
    first_name: str | None = None
    name: str | None = None
    username: str | None = None
    tag: str | None = None
    user_chat_id: str | None = None
    bot_is_active: bool | None = None
    description: str | None = None
    avatar_url: str | None = None
    banner_url: str | None = None
    is_premium: bool | None = None
    is_official: bool | None = None
    is_online: bool | None = None
    last_seen: int | float | None = None
    bot_owner_id: str | None = None
    can_join_groups: bool | None = None
    supports_inline_queries: bool | None = None
    privacy_mode: bool | None = None

    @property
    def full_name(self) -> str | None:
        return self.name or self.first_name


class Chat(TelegramObject):
    id: str | int
    type: str | None = "private"
    title: str | None = None
    username: str | None = None
    description: str | None = None
    photo: str | None = None
    avatar_url: str | None = None
    logo_url: str | None = None
    banner_url: str | None = None
    member_count: int | float | None = None
    is_public: bool | None = None
    is_verified: bool | None = None


class MediaVariant(TelegramObject):
    variant_type: str | None = None
    width: int | float | None = None
    height: int | float | None = None
    size: int | float | None = None
    file_url: str | None = None
    file_id: str | None = None
    bitrate: int | float | None = None
    quality: str | None = None


class MediaFile(TelegramObject):
    type: str | None = None
    media_type: str | None = None
    file_id: str | None = None
    file_url: str | None = None
    thumbnail_url: str | None = None
    duration: int | float | None = None
    width: int | float | None = None
    height: int | float | None = None
    file_name: str | None = None
    file_size: int | float | None = None
    mime_type: str | None = None
    bitrate: int | float | None = None
    fps: int | float | None = None
    codec: str | None = None
    sticker_id: str | None = None
    pack_id: str | None = None
    sticker_type: str | None = None
    associated_emojis: list[str] | None = None
    variants: list[MediaVariant] | None = None


class MessageEntity(TelegramObject):
    type: str
    offset: int
    length: int
    url: str | None = None
    user: User | None = None


class WebAppInfo(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    url: str
    bot_id: str | None = None
    mini_app_id: str | None = None


class InlineKeyboardButton(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    text: str
    url: str | None = None
    callback_data: str | None = None
    web_app: WebAppInfo | None = None


class ReplyKeyboardButton(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    text: str
    request_contact: bool | None = None
    request_location: bool | None = None
    web_app: WebAppInfo | None = None


class InlineKeyboardMarkup(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    inline_keyboard: list[list[InlineKeyboardButton]]


class ReplyKeyboardMarkup(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    keyboard: list[list[ReplyKeyboardButton]]
    resize_keyboard: bool | None = None
    one_time_keyboard: bool | None = None
    selective: bool | None = None


class ReplyKeyboardRemove(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    remove_keyboard: Literal[True]
    selective: bool | None = None


class ForceReply(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    force_reply: Literal[True]
    selective: bool | None = None


class WebAppData(TelegramObject):
    data: str
    button_text: str


class ForwardOrigin(TelegramObject):
    chat_id: str | int
    message_id: str | int
    sender_id: str | None = None
    sender_name: str | None = None
    sender_logo: str | None = None
    date: int | float | None = None
    forward_chain_count: int | float | None = None
    original_message_id: str | None = None


class ReactionCount(TelegramObject):
    reaction: str
    count: int | float
    reacted_by_you: bool | None = None


class Message(TelegramObject):
    message_id: str | int
    date: DateTime | None = None
    timestamp: int | float | None = None
    chat: Chat
    from_user: User | None = Field(None, alias="from")
    sender_id: str | None = None
    text: str | None = None
    content: str | None = None
    original_content: str | None = None
    content_type: str | None = None
    is_edited: bool | None = None
    is_bot_message: bool | None = None
    edit_date: int | float | None = None
    caption: str | None = None
    entities: list[MessageEntity] | None = None
    reply_markup: ReplyMarkup | None = None
    web_app_data: WebAppData | None = None
    reply_to_message: Message | None = None
    forward_origin: ForwardOrigin | None = None
    via_bot: User | None = None
    message_thread_id: str | int | None = None
    is_mentioned_you: bool | None = None
    is_system_message: bool | None = None
    temp_id: str | None = None
    media_items: list[MediaFile] | None = None
    photo: list[MediaFile] | None = None
    video: MediaFile | None = None
    video_note: MediaFile | None = None
    audio: MediaFile | None = None
    voice: MediaFile | None = None
    document: MediaFile | None = None
    animation: MediaFile | None = None
    sticker: MediaFile | None = None
    reactions: list[ReactionCount] | None = None

    def _send(
        self, method: str, payload: dict[str, Any], reply: bool = False
    ) -> RiseonlyMethod[Any]:
        from ..methods import METHOD_CLASSES

        fields = {"chat_id": self.chat.id, **payload}
        if fields.get("message_thread_id") is None:
            fields["message_thread_id"] = self.message_thread_id
        if reply and fields.get("reply_to_message_id") is None:
            fields["reply_to_message_id"] = self.message_id
        return METHOD_CLASSES[method](**fields).as_(self.bot)

    def answer(
        self,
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
    ) -> SendMessage:
        return cast(
            "SendMessage",
            self._send(
                "sendMessage",
                {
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
                },
                reply=False,
            ),
        )

    def reply(
        self,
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
    ) -> SendMessage:
        return cast(
            "SendMessage",
            self._send(
                "sendMessage",
                {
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
                },
                reply=True,
            ),
        )

    def answer_photo(
        self,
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
    ) -> SendPhoto:
        return cast(
            "SendPhoto",
            self._send(
                "sendPhoto",
                {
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
                },
                reply=False,
            ),
        )

    def reply_photo(
        self,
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
    ) -> SendPhoto:
        return cast(
            "SendPhoto",
            self._send(
                "sendPhoto",
                {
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
                },
                reply=True,
            ),
        )

    def answer_video(
        self,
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
    ) -> SendVideo:
        return cast(
            "SendVideo",
            self._send(
                "sendVideo",
                {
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
                },
                reply=False,
            ),
        )

    def reply_video(
        self,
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
    ) -> SendVideo:
        return cast(
            "SendVideo",
            self._send(
                "sendVideo",
                {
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
                },
                reply=True,
            ),
        )

    def answer_audio(
        self,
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
    ) -> SendAudio:
        return cast(
            "SendAudio",
            self._send(
                "sendAudio",
                {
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
                },
                reply=False,
            ),
        )

    def reply_audio(
        self,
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
    ) -> SendAudio:
        return cast(
            "SendAudio",
            self._send(
                "sendAudio",
                {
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
                },
                reply=True,
            ),
        )

    def answer_voice(
        self,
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
    ) -> SendVoice:
        return cast(
            "SendVoice",
            self._send(
                "sendVoice",
                {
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
                },
                reply=False,
            ),
        )

    def reply_voice(
        self,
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
    ) -> SendVoice:
        return cast(
            "SendVoice",
            self._send(
                "sendVoice",
                {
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
                },
                reply=True,
            ),
        )

    def answer_document(
        self,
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
    ) -> SendDocument:
        return cast(
            "SendDocument",
            self._send(
                "sendDocument",
                {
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
                },
                reply=False,
            ),
        )

    def reply_document(
        self,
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
    ) -> SendDocument:
        return cast(
            "SendDocument",
            self._send(
                "sendDocument",
                {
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
                },
                reply=True,
            ),
        )

    def answer_animation(
        self,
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
    ) -> SendAnimation:
        return cast(
            "SendAnimation",
            self._send(
                "sendAnimation",
                {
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
                },
                reply=False,
            ),
        )

    def reply_animation(
        self,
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
    ) -> SendAnimation:
        return cast(
            "SendAnimation",
            self._send(
                "sendAnimation",
                {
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
                },
                reply=True,
            ),
        )

    def edit_text(
        self,
        text: str,
        *,
        parse_mode: str | Default | None = Default("parse_mode"),
        reply_markup: ReplyMarkupInput | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> EditMessageText:
        from ..methods import EditMessageText

        return EditMessageText(
            chat_id=self.chat.id,
            message_id=self.message_id,
            text=text,
            parse_mode=parse_mode,
            reply_markup=reply_markup,
            requestId=requestId,
            request_id=request_id,
            signal=signal,
            timeoutMs=timeoutMs,
            timeout_ms=timeout_ms,
            request_timeout=request_timeout,
        ).as_(self.bot)

    def delete(
        self,
        *,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> DeleteMessage:
        from ..methods import DeleteMessage

        return DeleteMessage(
            chat_id=self.chat.id,
            message_id=self.message_id,
            requestId=requestId,
            request_id=request_id,
            signal=signal,
            timeoutMs=timeoutMs,
            timeout_ms=timeout_ms,
            request_timeout=request_timeout,
        ).as_(self.bot)


class CallbackQuery(TelegramObject):
    id: str
    from_user: User = Field(alias="from")
    message: Message | None = None
    inline_message_id: str | None = None
    chat_instance: str | None = None
    data: str | None = None
    game_short_name: str | None = None

    def answer(
        self,
        text: str | None = None,
        show_alert: bool | None = False,
        *,
        url: str | None = None,
        requestId: str | None = None,
        request_id: str | None = None,
        signal: AbortSignal | None = None,
        timeoutMs: int | float | None = None,
        timeout_ms: int | float | None = None,
        request_timeout: int | float | None = None,
    ) -> AnswerCallbackQuery:
        from ..methods import AnswerCallbackQuery

        return AnswerCallbackQuery(
            callback_query_id=self.id,
            text=text,
            show_alert=show_alert,
            url=url,
            requestId=requestId,
            request_id=request_id,
            signal=signal,
            timeoutMs=timeoutMs,
            timeout_ms=timeout_ms,
            request_timeout=request_timeout,
        ).as_(self.bot)


class ChatMember(TelegramObject):
    user: User
    status: str


class ChatMemberUpdated(TelegramObject):
    chat: Chat
    from_user: User = Field(alias="from")
    date: DateTime
    old_chat_member: ChatMember
    new_chat_member: ChatMember


class Update(TelegramObject):
    update_id: int | float
    message: Message | None = None
    edited_message: Message | None = None
    callback_query: CallbackQuery | None = None
    chat_member: ChatMemberUpdated | None = None
    my_chat_member: ChatMemberUpdated | None = None

    @property
    def event_type(self) -> str:
        for name in UPDATE_TYPES:
            if getattr(self, name) is not None:
                return name
        raise UpdateTypeLookupError("Update does not contain a supported RiseOnly event.")

    @property
    def event(self) -> TelegramObject:
        return getattr(self, self.event_type)

    def __hash__(self) -> int:
        return hash((type(self), self.update_id))


class BotCommand(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    command: str
    description: str


class WebhookInfo(TelegramObject):
    url: str
    has_custom_certificate: bool
    pending_update_count: int | float
    last_error_date: int | float | None = None
    last_error_message: str | None = None
    max_connections: int | float | None = None
    allowed_updates: list[UpdateType] | None = None
    enabled: bool | None = None


class SetWebhookResult(TelegramObject):
    url: str
    enabled: bool


class BotName(TelegramObject):
    name: str


class BotDescription(TelegramObject):
    description: str


class UploadedMedia(TelegramObject):
    file_id: str
    file_url: str
    media_type: str
    mime_type: str
    file_size: int | float
    width: int | float | None = None
    height: int | float | None = None


class MediaReference(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    file_id: str | None = None
    url: str | None = None
    file_name: str | None = None
    mime_type: str | None = None
    thumbnail_url: str | None = None
    duration: int | float | None = None
    width: int | float | None = None
    height: int | float | None = None


class ProfilePhotoReference(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    url: str


KeyboardButton = ReplyKeyboardButton
ReplyMarkup = InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply


class BotCommandScopeDefault(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    type: Literal["default"] = "default"


class BotCommandScopeAllPrivateChats(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    type: Literal["all_private_chats"] = "all_private_chats"


class BotCommandScopeAllGroupChats(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    type: Literal["all_group_chats"] = "all_group_chats"


class BotCommandScopeChat(TelegramObject):
    model_config = ConfigDict(extra="forbid")
    type: Literal["chat"] = "chat"
    chat_id: str | int


class ErrorEvent(TelegramObject):
    update: Update
    exception: Exception


# Typed input dictionaries and model objects are both accepted by constructors.
MediaInput = str | MediaReference | wire.MediaReference
ReplyMarkupInput = ReplyMarkup | wire.ReplyMarkup
CommandScopeInput = (
    str
    | BotCommandScopeDefault
    | BotCommandScopeAllPrivateChats
    | BotCommandScopeAllGroupChats
    | BotCommandScopeChat
    | wire.BotCommandScope
)
ProfilePhotoInput = str | ProfilePhotoReference | wire.ProfilePhotoReference
BotCommandInput = BotCommand | wire.BotCommand

for _model in (
    User,
    Chat,
    MediaVariant,
    MediaFile,
    MessageEntity,
    WebAppInfo,
    InlineKeyboardButton,
    ReplyKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    ForceReply,
    WebAppData,
    ForwardOrigin,
    ReactionCount,
    Message,
    CallbackQuery,
    ChatMember,
    ChatMemberUpdated,
    Update,
    BotCommand,
    WebhookInfo,
    SetWebhookResult,
    BotName,
    BotDescription,
    UploadedMedia,
):
    _model.model_rebuild()
