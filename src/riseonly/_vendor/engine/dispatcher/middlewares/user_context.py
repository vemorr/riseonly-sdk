from dataclasses import dataclass
from typing import Any

from .base import BaseMiddleware

EVENT_CONTEXT_KEY = "event_context"
EVENT_FROM_USER_KEY = "event_from_user"
EVENT_CHAT_KEY = "event_chat"
EVENT_THREAD_ID_KEY = "event_thread_id"


@dataclass(frozen=True)
class EventContext:
    chat: Any = None
    user: Any = None
    thread_id: str | int | None = None
    business_connection_id: str | None = None
    is_guest: bool = False
    sender_chat: Any = None

    @property
    def user_id(self):
        return self.user.id if self.user else None

    @property
    def chat_id(self):
        return self.chat.id if self.chat else None


class UserContextMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        from riseonly.types import Update
        if not isinstance(event, Update):
            raise RuntimeError("UserContextMiddleware requires a RiseOnly Update")
        context = data[EVENT_CONTEXT_KEY] = self.resolve_event_context(event)
        for key, value in ((EVENT_FROM_USER_KEY, context.user),
                           (EVENT_CHAT_KEY, context.chat),
                           (EVENT_THREAD_ID_KEY, context.thread_id)):
            if value is not None:
                data[key] = value
        return await handler(event, data)

    @classmethod
    def resolve_event_context(cls, event):
        message = event.message or event.edited_message
        if message:
            return EventContext(chat=message.chat, user=message.from_user,
                                thread_id=message.message_thread_id)
        if event.callback_query:
            query = event.callback_query
            return EventContext(user=query.from_user,
                                chat=query.message.chat if query.message else None,
                                thread_id=query.message.message_thread_id if query.message else None)
        member = event.my_chat_member or event.chat_member
        if member:
            return EventContext(chat=member.chat, user=member.from_user)
        return EventContext()
