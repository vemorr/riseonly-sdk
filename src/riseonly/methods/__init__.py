# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Portfolio: https://vemorr.dev
"""Awaitable RiseOnly API methods, using the built-in request protocol.

Community-driven SDK by vemorr. These methods always use the RiseOnly transport.
"""

from typing import Any, ClassVar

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
    BotCommandScopeAllGroupChats,
    BotCommandScopeAllPrivateChats,
    BotCommandScopeChat,
    BotCommandScopeDefault,
    ProfilePhotoReference,
)

CommandScope = (
    str
    | BotCommandScopeDefault
    | BotCommandScopeAllPrivateChats
    | BotCommandScopeAllGroupChats
    | BotCommandScopeChat
)


class RiseonlyMethod(TelegramMethod[Any]):
    model_config = ConfigDict(extra="forbid")
    requestId: str | None = None
    request_id: str | None = None
    signal: AbortSignal | None = None
    timeoutMs: int | float | None = None
    timeout_ms: int | float | None = None
    request_timeout: int | float | None = None
    __returning__: ClassVar[Any] = Any
    __api_method__: ClassVar[str] = ""

    def __init__(self, **data: Any):
        super().__init__(**data)


class GetMe(RiseonlyMethod):
    __api_method__ = "getMe"


class GetStartLink(RiseonlyMethod):
    __api_method__ = "getStartLink"
    start_param: str | None = None


class SendMessage(RiseonlyMethod):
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


class SendPhoto(RiseonlyMethod):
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


class SendVideo(RiseonlyMethod):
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


class SendDocument(RiseonlyMethod):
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


class SendAudio(RiseonlyMethod):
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


class SendVoice(RiseonlyMethod):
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


class SendAnimation(RiseonlyMethod):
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


class UploadMedia(RiseonlyMethod):
    __api_method__ = "uploadMedia"
    url: str
    media_type: str


class EditMessageText(RiseonlyMethod):
    __api_method__ = "editMessageText"
    text: str
    chat_id: str | int | None = None
    message_id: str | int | None = None
    inline_message_id: str | None = None
    parse_mode: str | Default | None = Default("parse_mode")
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply | None
    ) = None


class DeleteMessage(RiseonlyMethod):
    __api_method__ = "deleteMessage"
    chat_id: str | int
    message_id: str | int


class SendChatAction(RiseonlyMethod):
    __api_method__ = "sendChatAction"
    chat_id: str | int
    action: str
    status_text: str | None = None


class GetUpdates(RiseonlyMethod):
    __api_method__ = "getUpdates"
    offset: int | None = None
    limit: int | None = None
    timeout: int | None = None
    allowed_updates: list[str] | None = None


class SetWebhook(RiseonlyMethod):
    __api_method__ = "setWebhook"
    url: str
    secret_token: str | None = None
    max_connections: int | None = None
    allowed_updates: list[str] | None = None
    drop_pending_updates: bool | None = None


class DeleteWebhook(RiseonlyMethod):
    __api_method__ = "deleteWebhook"
    drop_pending_updates: bool | None = None


class GetWebhookInfo(RiseonlyMethod):
    __api_method__ = "getWebhookInfo"


class SetMyCommands(RiseonlyMethod):
    __api_method__ = "setMyCommands"
    commands: list[BotCommand]
    scope: CommandScope | None = None
    language_code: str | None = None


class GetMyCommands(RiseonlyMethod):
    __api_method__ = "getMyCommands"
    scope: CommandScope | None = None
    language_code: str | None = None


class DeleteMyCommands(RiseonlyMethod):
    __api_method__ = "deleteMyCommands"
    scope: CommandScope | None = None
    language_code: str | None = None


class SetMyName(RiseonlyMethod):
    __api_method__ = "setMyName"
    name: str


class GetMyName(RiseonlyMethod):
    __api_method__ = "getMyName"


class SetMyDescription(RiseonlyMethod):
    __api_method__ = "setMyDescription"
    description: str


class GetMyDescription(RiseonlyMethod):
    __api_method__ = "getMyDescription"


class SetMyProfilePhoto(RiseonlyMethod):
    __api_method__ = "setMyProfilePhoto"
    photo: str | ProfilePhotoReference


class RemoveMyProfilePhoto(RiseonlyMethod):
    __api_method__ = "removeMyProfilePhoto"


class AnswerCallbackQuery(RiseonlyMethod):
    __api_method__ = "answerCallbackQuery"
    callback_query_id: str
    text: str | None = None
    show_alert: bool | None = None
    url: str | None = None


class GetChat(RiseonlyMethod):
    __api_method__ = "getChat"
    chat_id: str | int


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
