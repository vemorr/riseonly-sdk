from .base import TelegramObject


class RichBlock(TelegramObject):
    """
    This object represents a block in a rich formatted message. Currently, it can be any of the following types:

     - :class:`riseonly._vendor.engine.types.rich_block_paragraph.RichBlockParagraph`
     - :class:`riseonly._vendor.engine.types.rich_block_section_heading.RichBlockSectionHeading`
     - :class:`riseonly._vendor.engine.types.rich_block_preformatted.RichBlockPreformatted`
     - :class:`riseonly._vendor.engine.types.rich_block_footer.RichBlockFooter`
     - :class:`riseonly._vendor.engine.types.rich_block_divider.RichBlockDivider`
     - :class:`riseonly._vendor.engine.types.rich_block_mathematical_expression.RichBlockMathematicalExpression`
     - :class:`riseonly._vendor.engine.types.rich_block_anchor.RichBlockAnchor`
     - :class:`riseonly._vendor.engine.types.rich_block_list.RichBlockList`
     - :class:`riseonly._vendor.engine.types.rich_block_block_quotation.RichBlockBlockQuotation`
     - :class:`riseonly._vendor.engine.types.rich_block_expandable_block_quotation.RichBlockExpandableBlockQuotation`
     - :class:`riseonly._vendor.engine.types.rich_block_pull_quotation.RichBlockPullQuotation`
     - :class:`riseonly._vendor.engine.types.rich_block_collage.RichBlockCollage`
     - :class:`riseonly._vendor.engine.types.rich_block_slideshow.RichBlockSlideshow`
     - :class:`riseonly._vendor.engine.types.rich_block_table.RichBlockTable`
     - :class:`riseonly._vendor.engine.types.rich_block_details.RichBlockDetails`
     - :class:`riseonly._vendor.engine.types.rich_block_map.RichBlockMap`
     - :class:`riseonly._vendor.engine.types.rich_block_buttons.RichBlockButtons`
     - :class:`riseonly._vendor.engine.types.rich_block_animation.RichBlockAnimation`
     - :class:`riseonly._vendor.engine.types.rich_block_audio.RichBlockAudio`
     - :class:`riseonly._vendor.engine.types.rich_block_document.RichBlockDocument`
     - :class:`riseonly._vendor.engine.types.rich_block_photo.RichBlockPhoto`
     - :class:`riseonly._vendor.engine.types.rich_block_video.RichBlockVideo`
     - :class:`riseonly._vendor.engine.types.rich_block_voice_note.RichBlockVoiceNote`
     - :class:`riseonly._vendor.engine.types.rich_block_thinking.RichBlockThinking`

    Source: https://core.telegram.org/bots/api#richblock
    """
