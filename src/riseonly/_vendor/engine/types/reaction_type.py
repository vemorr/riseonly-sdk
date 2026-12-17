from .base import TelegramObject


class ReactionType(TelegramObject):
    """
    This object describes the type of a reaction. Currently, it can be one of

     - :class:`riseonly._vendor.engine.types.reaction_type_emoji.ReactionTypeEmoji`
     - :class:`riseonly._vendor.engine.types.reaction_type_custom_emoji.ReactionTypeCustomEmoji`
     - :class:`riseonly._vendor.engine.types.reaction_type_paid.ReactionTypePaid`

    Source: https://core.telegram.org/bots/api#reactiontype
    """
