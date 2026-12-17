from __future__ import annotations

from .base import MutableTelegramObject


class PassportElementError(MutableTelegramObject):
    """
    This object represents an error in the Telegram Passport element which was submitted that should be resolved by the user. It should be one of:

     - :class:`riseonly._vendor.engine.types.passport_element_error_data_field.PassportElementErrorDataField`
     - :class:`riseonly._vendor.engine.types.passport_element_error_front_side.PassportElementErrorFrontSide`
     - :class:`riseonly._vendor.engine.types.passport_element_error_reverse_side.PassportElementErrorReverseSide`
     - :class:`riseonly._vendor.engine.types.passport_element_error_selfie.PassportElementErrorSelfie`
     - :class:`riseonly._vendor.engine.types.passport_element_error_file.PassportElementErrorFile`
     - :class:`riseonly._vendor.engine.types.passport_element_error_files.PassportElementErrorFiles`
     - :class:`riseonly._vendor.engine.types.passport_element_error_translation_file.PassportElementErrorTranslationFile`
     - :class:`riseonly._vendor.engine.types.passport_element_error_translation_files.PassportElementErrorTranslationFiles`
     - :class:`riseonly._vendor.engine.types.passport_element_error_unspecified.PassportElementErrorUnspecified`

    Source: https://core.telegram.org/bots/api#passportelementerror
    """
