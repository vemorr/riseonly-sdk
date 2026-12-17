from .base import TelegramObject


class InputPollOptionMedia(TelegramObject):
    """
    This object represents the content of a poll option to be sent. It should be one of

     - :class:`riseonly._vendor.engine.types.input_media_animation.InputMediaAnimation`
     - :class:`riseonly._vendor.engine.types.input_media_link.InputMediaLink`
     - :class:`riseonly._vendor.engine.types.input_media_live_photo.InputMediaLivePhoto`
     - :class:`riseonly._vendor.engine.types.input_media_location.InputMediaLocation`
     - :class:`riseonly._vendor.engine.types.input_media_photo.InputMediaPhoto`
     - :class:`riseonly._vendor.engine.types.input_media_sticker.InputMediaSticker`
     - :class:`riseonly._vendor.engine.types.input_media_venue.InputMediaVenue`
     - :class:`riseonly._vendor.engine.types.input_media_video.InputMediaVideo`

    Source: https://core.telegram.org/bots/api#inputpolloptionmedia
    """
