# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""RiseOnly event models for vemorr's community-driven SDK.

Extending bundled event objects keeps filters, middleware and FSM interoperable;
RiseOnly string IDs and its media schema remain native to the wire protocol.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, model_validator

from riseonly._vendor.engine import types as telegram
from riseonly._vendor.engine.types import TelegramObject
from riseonly._vendor.engine.types.custom import DateTime


class User(telegram.User):
    id: str | int  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    name: str | None = None
    tag: str | None = None
    avatar_url: str | None = None
    description: str | None = None
    user_chat_id: str | None = None


class Chat(telegram.Chat):
    id: str | int  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    type: str = "private"
    photo: Any = None
    avatar_url: str | None = None
    member_count: int | None = None


class MediaVariant(TelegramObject):
    variant_type: str | None = None
    width: int | None = None
    height: int | None = None
    size: int | None = None
    file_url: str | None = None
    file_id: str | None = None
    bitrate: int | None = None
    quality: str | None = None


class MediaFile(TelegramObject):
    type: str | None = None
    media_type: str | None = None
    file_id: str | None = None
    file_url: str | None = None
    thumbnail_url: str | None = None
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    file_name: str | None = None
    file_size: int | None = None
    mime_type: str | None = None
    bitrate: int | None = None
    fps: float | None = None
    codec: str | None = None
    sticker_id: str | None = None
    pack_id: str | None = None
    sticker_type: str | None = None
    associated_emojis: list[str] | None = None
    variants: list[MediaVariant] | None = None


class MessageEntity(telegram.MessageEntity):
    user: User | None = None


class ForwardOrigin(TelegramObject):
    chat_id: str
    message_id: str
    sender_id: str | None = None
    sender_name: str | None = None
    sender_logo: str | None = None
    date: int | float | None = None
    forward_chain_count: int | None = None
    original_message_id: str | None = None


class ReactionCount(TelegramObject):
    reaction: str
    count: int
    reacted_by_you: bool | None = None


class ReplyParameters(telegram.ReplyParameters):
    message_id: str | int  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.


class Message(telegram.Message):
    # The API can omit the date; keep unknown times distinct from real timestamps.
    date: DateTime | None = None  # type: ignore[assignment]
    message_id: str | int  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    chat: Chat
    from_user: User | None = Field(None, alias="from")
    sender_chat: Chat | None = None
    sender_id: str | None = None
    message_thread_id: str | int | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    reply_to_message: Message | None = None
    via_bot: User | None = None
    entities: list[MessageEntity] | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    caption_entities: list[MessageEntity] | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    forward_origin: ForwardOrigin | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    photo: list[MediaFile] | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    video: MediaFile | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    video_note: MediaFile | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    audio: MediaFile | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    voice: MediaFile | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    document: MediaFile | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    animation: MediaFile | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    sticker: MediaFile | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    media_items: list[MediaFile] | None = None
    reactions: list[ReactionCount] | None = None
    reply_markup: Any = None
    content: str | None = None
    is_mentioned_you: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def mark_topic(cls, value):
        if isinstance(value, dict) and value.get("message_thread_id") is not None:
            return {"is_topic_message": True, **value}
        return value

    def _send(self, method, payload, reply=False):
        from ..methods import METHOD_CLASSES

        fields = {"chat_id": self.chat.id, **payload}
        if self.message_thread_id is not None:
            fields.setdefault("message_thread_id", self.message_thread_id)
        if reply:
            fields.setdefault("reply_to_message_id", self.message_id)
        return METHOD_CLASSES[method](**fields).as_(self.bot)

    def answer(self, text: str, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendMessage", {"text": text, **kwargs})

    def reply(self, text: str, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendMessage", {"text": text, **kwargs}, reply=True)

    def edit_text(self, text: str, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        from ..methods import EditMessageText

        return EditMessageText(
            chat_id=self.chat.id, message_id=self.message_id, text=text, **kwargs
        ).as_(self.bot)

    def delete(self, **kwargs):
        from ..methods import DeleteMessage

        return DeleteMessage(chat_id=self.chat.id, message_id=self.message_id, **kwargs).as_(
            self.bot
        )

    def answer_photo(self, photo, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendPhoto", {"photo": photo, **kwargs}, reply=False)

    def reply_photo(self, photo, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendPhoto", {"photo": photo, **kwargs}, reply=True)

    def answer_video(self, video, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendVideo", {"video": video, **kwargs}, reply=False)

    def reply_video(self, video, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendVideo", {"video": video, **kwargs}, reply=True)

    def answer_audio(self, audio, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendAudio", {"audio": audio, **kwargs}, reply=False)

    def reply_audio(self, audio, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendAudio", {"audio": audio, **kwargs}, reply=True)

    def answer_voice(self, voice, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendVoice", {"voice": voice, **kwargs}, reply=False)

    def reply_voice(self, voice, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendVoice", {"voice": voice, **kwargs}, reply=True)

    def answer_document(self, document, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendDocument", {"document": document, **kwargs}, reply=False)

    def reply_document(self, document, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendDocument", {"document": document, **kwargs}, reply=True)

    def answer_animation(self, animation, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendAnimation", {"animation": animation, **kwargs}, reply=False)

    def reply_animation(self, animation, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        return self._send("sendAnimation", {"animation": animation, **kwargs}, reply=True)


class CallbackQuery(telegram.CallbackQuery):
    from_user: User = Field(alias="from")
    message: Message | None = None
    chat_instance: str | None = None  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.

    def answer(self, text=None, show_alert=False, **kwargs):  # type: ignore[override]  # RiseOnly schema/shortcuts differ from Telegram.
        from ..methods import AnswerCallbackQuery

        return AnswerCallbackQuery(
            callback_query_id=self.id, text=text, show_alert=show_alert, **kwargs
        ).as_(self.bot)


class ChatMember(TelegramObject):
    user: User
    status: str


class ChatMemberUpdated(telegram.ChatMemberUpdated):
    chat: Chat
    from_user: User = Field(alias="from")
    old_chat_member: ChatMember  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.
    new_chat_member: ChatMember  # type: ignore[assignment]  # RiseOnly schema/shortcuts differ from Telegram.


class Update(telegram.Update):
    message: Message | None = None
    edited_message: Message | None = None
    callback_query: CallbackQuery | None = None
    chat_member: ChatMemberUpdated | None = None
    my_chat_member: ChatMemberUpdated | None = None


class UploadedMedia(TelegramObject):
    file_id: str
    file_url: str
    media_type: str
    mime_type: str
    file_size: int
    width: int | None = None
    height: int | None = None


class BotName(TelegramObject):
    name: str


class BotDescription(TelegramObject):
    description: str


class SetWebhookResult(TelegramObject):
    url: str
    enabled: bool


class WebhookInfo(TelegramObject):
    url: str
    has_custom_certificate: bool = False
    pending_update_count: int = 0
    last_error_date: int | None = None
    last_error_message: str | None = None
    max_connections: int | None = None
    allowed_updates: list[str] | None = None
    enabled: bool | None = None


class ErrorEvent(telegram.ErrorEvent):
    update: Update


Message.model_rebuild()
Update.model_rebuild()
