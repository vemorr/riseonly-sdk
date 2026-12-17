from .base import TelegramObject


class InputRichBlock(TelegramObject):
    """
    This object represents a block in a rich formatted message to be sent. Currently, it can be any of the following types:

     - :class:`riseonly._vendor.engine.types.input_rich_block_paragraph.InputRichBlockParagraph`
     - :class:`riseonly._vendor.engine.types.input_rich_block_section_heading.InputRichBlockSectionHeading`
     - :class:`riseonly._vendor.engine.types.input_rich_block_preformatted.InputRichBlockPreformatted`
     - :class:`riseonly._vendor.engine.types.input_rich_block_footer.InputRichBlockFooter`
     - :class:`riseonly._vendor.engine.types.input_rich_block_divider.InputRichBlockDivider`
     - :class:`riseonly._vendor.engine.types.input_rich_block_mathematical_expression.InputRichBlockMathematicalExpression`
     - :class:`riseonly._vendor.engine.types.input_rich_block_anchor.InputRichBlockAnchor`
     - :class:`riseonly._vendor.engine.types.input_rich_block_list.InputRichBlockList`
     - :class:`riseonly._vendor.engine.types.input_rich_block_block_quotation.InputRichBlockBlockQuotation`
     - :class:`riseonly._vendor.engine.types.input_rich_block_expandable_block_quotation.InputRichBlockExpandableBlockQuotation`
     - :class:`riseonly._vendor.engine.types.input_rich_block_pull_quotation.InputRichBlockPullQuotation`
     - :class:`riseonly._vendor.engine.types.input_rich_block_collage.InputRichBlockCollage`
     - :class:`riseonly._vendor.engine.types.input_rich_block_slideshow.InputRichBlockSlideshow`
     - :class:`riseonly._vendor.engine.types.input_rich_block_table.InputRichBlockTable`
     - :class:`riseonly._vendor.engine.types.input_rich_block_details.InputRichBlockDetails`
     - :class:`riseonly._vendor.engine.types.input_rich_block_map.InputRichBlockMap`
     - :class:`riseonly._vendor.engine.types.input_rich_block_buttons.InputRichBlockButtons`
     - :class:`riseonly._vendor.engine.types.input_rich_block_animation.InputRichBlockAnimation`
     - :class:`riseonly._vendor.engine.types.input_rich_block_audio.InputRichBlockAudio`
     - :class:`riseonly._vendor.engine.types.input_rich_block_document.InputRichBlockDocument`
     - :class:`riseonly._vendor.engine.types.input_rich_block_photo.InputRichBlockPhoto`
     - :class:`riseonly._vendor.engine.types.input_rich_block_video.InputRichBlockVideo`
     - :class:`riseonly._vendor.engine.types.input_rich_block_voice_note.InputRichBlockVoiceNote`
     - :class:`riseonly._vendor.engine.types.input_rich_block_thinking.InputRichBlockThinking`

    Source: https://core.telegram.org/bots/api#inputrichblock
    """
