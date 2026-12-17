# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Wire constants for the RiseOnly Bot API."""

DEFAULT_API_BASE = "https://api.riseonly.net"
CANONICAL_API_PREFIX = "/api/bot/v1"
WEBHOOK_SECRET_HEADER = "x-riseonly-bot-api-secret-token"
IDEMPOTENCY_HEADER = "x-request-id"
SUPPORTED_METHODS = (
    "getMe",
    "getStartLink",
    "sendMessage",
    "sendPhoto",
    "sendVideo",
    "sendDocument",
    "sendAudio",
    "sendVoice",
    "sendAnimation",
    "uploadMedia",
    "editMessageText",
    "deleteMessage",
    "sendChatAction",
    "getUpdates",
    "setWebhook",
    "deleteWebhook",
    "getWebhookInfo",
    "setMyCommands",
    "getMyCommands",
    "deleteMyCommands",
    "setMyName",
    "getMyName",
    "setMyDescription",
    "getMyDescription",
    "setMyProfilePhoto",
    "removeMyProfilePhoto",
    "answerCallbackQuery",
    "getChat",
)
UPDATE_TYPES = ("message", "edited_message", "callback_query", "chat_member", "my_chat_member")
CHAT_ACTIONS = (
    "typing",
    "upload_photo",
    "record_video",
    "upload_video",
    "record_voice",
    "upload_voice",
    "upload_document",
    "choose_sticker",
    "find_location",
    "record_video_note",
    "upload_video_note",
)
COMMAND_SCOPES = ("default", "all_private_chats", "all_group_chats", "all_chat_administrators")
CHAT_MEMBER_STATUSES = ("creator", "administrator", "member", "left", "kicked")
