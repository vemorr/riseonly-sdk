from riseonly._vendor.engine.types import TelegramObject


class MessageOrigin(TelegramObject):
    """
    This object describes the origin of a message. It can be one of

     - :class:`riseonly._vendor.engine.types.message_origin_user.MessageOriginUser`
     - :class:`riseonly._vendor.engine.types.message_origin_hidden_user.MessageOriginHiddenUser`
     - :class:`riseonly._vendor.engine.types.message_origin_chat.MessageOriginChat`
     - :class:`riseonly._vendor.engine.types.message_origin_channel.MessageOriginChannel`

    Source: https://core.telegram.org/bots/api#messageorigin
    """
