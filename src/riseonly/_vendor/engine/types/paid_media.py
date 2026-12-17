from .base import TelegramObject


class PaidMedia(TelegramObject):
    """
    This object describes paid media. Currently, it can be one of

     - :class:`riseonly._vendor.engine.types.paid_media_live_photo.PaidMediaLivePhoto`
     - :class:`riseonly._vendor.engine.types.paid_media_photo.PaidMediaPhoto`
     - :class:`riseonly._vendor.engine.types.paid_media_preview.PaidMediaPreview`
     - :class:`riseonly._vendor.engine.types.paid_media_video.PaidMediaVideo`

    Source: https://core.telegram.org/bots/api#paidmedia
    """
