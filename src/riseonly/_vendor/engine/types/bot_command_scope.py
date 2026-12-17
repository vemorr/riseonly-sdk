from __future__ import annotations

from .base import TelegramObject


class BotCommandScope(TelegramObject):
    """
    This object represents the scope to which bot commands are applied. Currently, the following 7 scopes are supported:

     - :class:`riseonly._vendor.engine.types.bot_command_scope_default.BotCommandScopeDefault`
     - :class:`riseonly._vendor.engine.types.bot_command_scope_all_private_chats.BotCommandScopeAllPrivateChats`
     - :class:`riseonly._vendor.engine.types.bot_command_scope_all_group_chats.BotCommandScopeAllGroupChats`
     - :class:`riseonly._vendor.engine.types.bot_command_scope_all_chat_administrators.BotCommandScopeAllChatAdministrators`
     - :class:`riseonly._vendor.engine.types.bot_command_scope_chat.BotCommandScopeChat`
     - :class:`riseonly._vendor.engine.types.bot_command_scope_chat_administrators.BotCommandScopeChatAdministrators`
     - :class:`riseonly._vendor.engine.types.bot_command_scope_chat_member.BotCommandScopeChatMember`

    Source: https://core.telegram.org/bots/api#botcommandscope
    """
