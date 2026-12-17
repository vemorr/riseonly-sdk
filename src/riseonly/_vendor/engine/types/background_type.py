from .base import TelegramObject


class BackgroundType(TelegramObject):
    """
    This object describes the type of a background. Currently, it can be one of

     - :class:`riseonly._vendor.engine.types.background_type_fill.BackgroundTypeFill`
     - :class:`riseonly._vendor.engine.types.background_type_wallpaper.BackgroundTypeWallpaper`
     - :class:`riseonly._vendor.engine.types.background_type_pattern.BackgroundTypePattern`
     - :class:`riseonly._vendor.engine.types.background_type_chat_theme.BackgroundTypeChatTheme`

    Source: https://core.telegram.org/bots/api#backgroundtype
    """
