from riseonly._vendor.engine.types import TelegramObject


class MaybeInaccessibleMessage(TelegramObject):
    """
    This object describes a message that can be inaccessible to the bot. It can be one of

     - :class:`riseonly._vendor.engine.types.message.Message`
     - :class:`riseonly._vendor.engine.types.inaccessible_message.InaccessibleMessage`

    Source: https://core.telegram.org/bots/api#maybeinaccessiblemessage
    """
