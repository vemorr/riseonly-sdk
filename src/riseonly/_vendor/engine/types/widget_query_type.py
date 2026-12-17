from .base import TelegramObject


class WidgetQueryType(TelegramObject):
    """
    This object describes the type of a query from a widget. Currently, it can be one of

     - :class:`riseonly._vendor.engine.types.widget_query_type_data.WidgetQueryTypeData`
     - :class:`riseonly._vendor.engine.types.widget_query_type_sign_data.WidgetQueryTypeSignData`
     - :class:`riseonly._vendor.engine.types.widget_query_type_sent_transaction.WidgetQueryTypeSentTransaction`

    Source: https://core.telegram.org/bots/api#widgetquerytype
    """
