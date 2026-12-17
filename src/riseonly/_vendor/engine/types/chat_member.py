from __future__ import annotations

from .base import TelegramObject


class ChatMember(TelegramObject):
    """
    This object contains information about one member of a chat. Currently, the following 6 types of chat members are supported:

     - :class:`riseonly._vendor.engine.types.chat_member_owner.ChatMemberOwner`
     - :class:`riseonly._vendor.engine.types.chat_member_administrator.ChatMemberAdministrator`
     - :class:`riseonly._vendor.engine.types.chat_member_member.ChatMemberMember`
     - :class:`riseonly._vendor.engine.types.chat_member_restricted.ChatMemberRestricted`
     - :class:`riseonly._vendor.engine.types.chat_member_left.ChatMemberLeft`
     - :class:`riseonly._vendor.engine.types.chat_member_banned.ChatMemberBanned`

    Source: https://core.telegram.org/bots/api#chatmember
    """
