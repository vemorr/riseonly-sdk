from .base import TelegramObject


class RichText(TelegramObject):
    """
    This object represents a rich formatted text. Currently, it can be either a String for plain text, an Array of :class:`riseonly._vendor.engine.types.rich_text.RichText`, or any of the following types:

     - :class:`riseonly._vendor.engine.types.rich_text_bold.RichTextBold`
     - :class:`riseonly._vendor.engine.types.rich_text_italic.RichTextItalic`
     - :class:`riseonly._vendor.engine.types.rich_text_underline.RichTextUnderline`
     - :class:`riseonly._vendor.engine.types.rich_text_strikethrough.RichTextStrikethrough`
     - :class:`riseonly._vendor.engine.types.rich_text_spoiler.RichTextSpoiler`
     - :class:`riseonly._vendor.engine.types.rich_text_date_time.RichTextDateTime`
     - :class:`riseonly._vendor.engine.types.rich_text_text_mention.RichTextTextMention`
     - :class:`riseonly._vendor.engine.types.rich_text_subscript.RichTextSubscript`
     - :class:`riseonly._vendor.engine.types.rich_text_superscript.RichTextSuperscript`
     - :class:`riseonly._vendor.engine.types.rich_text_marked.RichTextMarked`
     - :class:`riseonly._vendor.engine.types.rich_text_code.RichTextCode`
     - :class:`riseonly._vendor.engine.types.rich_text_custom_emoji.RichTextCustomEmoji`
     - :class:`riseonly._vendor.engine.types.rich_text_mathematical_expression.RichTextMathematicalExpression`
     - :class:`riseonly._vendor.engine.types.rich_text_url.RichTextUrl`
     - :class:`riseonly._vendor.engine.types.rich_text_email_address.RichTextEmailAddress`
     - :class:`riseonly._vendor.engine.types.rich_text_phone_number.RichTextPhoneNumber`
     - :class:`riseonly._vendor.engine.types.rich_text_bank_card_number.RichTextBankCardNumber`
     - :class:`riseonly._vendor.engine.types.rich_text_ton_address.RichTextTonAddress`
     - :class:`riseonly._vendor.engine.types.rich_text_mention.RichTextMention`
     - :class:`riseonly._vendor.engine.types.rich_text_hashtag.RichTextHashtag`
     - :class:`riseonly._vendor.engine.types.rich_text_cashtag.RichTextCashtag`
     - :class:`riseonly._vendor.engine.types.rich_text_bot_command.RichTextBotCommand`
     - :class:`riseonly._vendor.engine.types.rich_text_button.RichTextButton`
     - :class:`riseonly._vendor.engine.types.rich_text_anchor.RichTextAnchor`
     - :class:`riseonly._vendor.engine.types.rich_text_anchor_link.RichTextAnchorLink`
     - :class:`riseonly._vendor.engine.types.rich_text_reference.RichTextReference`
     - :class:`riseonly._vendor.engine.types.rich_text_reference_link.RichTextReferenceLink`

    Source: https://core.telegram.org/bots/api#richtext
    """
