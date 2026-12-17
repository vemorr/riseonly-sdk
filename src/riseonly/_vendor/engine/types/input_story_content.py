from __future__ import annotations

from .base import TelegramObject


class InputStoryContent(TelegramObject):
    """
    This object describes the content of a story to post. Currently, it can be one of

     - :class:`riseonly._vendor.engine.types.input_story_content_photo.InputStoryContentPhoto`
     - :class:`riseonly._vendor.engine.types.input_story_content_video.InputStoryContentVideo`

    Source: https://core.telegram.org/bots/api#inputstorycontent
    """
