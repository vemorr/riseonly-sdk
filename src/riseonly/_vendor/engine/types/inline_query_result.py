from __future__ import annotations

from .base import MutableTelegramObject


class InlineQueryResult(MutableTelegramObject):
    """
    This object represents one result of an inline query. Telegram clients currently support results of the following 20 types:

     - :class:`riseonly._vendor.engine.types.inline_query_result_cached_audio.InlineQueryResultCachedAudio`
     - :class:`riseonly._vendor.engine.types.inline_query_result_cached_document.InlineQueryResultCachedDocument`
     - :class:`riseonly._vendor.engine.types.inline_query_result_cached_gif.InlineQueryResultCachedGif`
     - :class:`riseonly._vendor.engine.types.inline_query_result_cached_mpeg4_gif.InlineQueryResultCachedMpeg4Gif`
     - :class:`riseonly._vendor.engine.types.inline_query_result_cached_photo.InlineQueryResultCachedPhoto`
     - :class:`riseonly._vendor.engine.types.inline_query_result_cached_sticker.InlineQueryResultCachedSticker`
     - :class:`riseonly._vendor.engine.types.inline_query_result_cached_video.InlineQueryResultCachedVideo`
     - :class:`riseonly._vendor.engine.types.inline_query_result_cached_voice.InlineQueryResultCachedVoice`
     - :class:`riseonly._vendor.engine.types.inline_query_result_article.InlineQueryResultArticle`
     - :class:`riseonly._vendor.engine.types.inline_query_result_audio.InlineQueryResultAudio`
     - :class:`riseonly._vendor.engine.types.inline_query_result_contact.InlineQueryResultContact`
     - :class:`riseonly._vendor.engine.types.inline_query_result_game.InlineQueryResultGame`
     - :class:`riseonly._vendor.engine.types.inline_query_result_document.InlineQueryResultDocument`
     - :class:`riseonly._vendor.engine.types.inline_query_result_gif.InlineQueryResultGif`
     - :class:`riseonly._vendor.engine.types.inline_query_result_location.InlineQueryResultLocation`
     - :class:`riseonly._vendor.engine.types.inline_query_result_mpeg4_gif.InlineQueryResultMpeg4Gif`
     - :class:`riseonly._vendor.engine.types.inline_query_result_photo.InlineQueryResultPhoto`
     - :class:`riseonly._vendor.engine.types.inline_query_result_venue.InlineQueryResultVenue`
     - :class:`riseonly._vendor.engine.types.inline_query_result_video.InlineQueryResultVideo`
     - :class:`riseonly._vendor.engine.types.inline_query_result_voice.InlineQueryResultVoice`

    **Note:** All URLs passed in inline query results will be available to end users and therefore must be assumed to be **public**.

    Source: https://core.telegram.org/bots/api#inlinequeryresult
    """
