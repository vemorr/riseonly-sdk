from abc import ABC

from riseonly._vendor.engine.handlers import BaseHandler
from riseonly._vendor.engine.types import ShippingQuery, User


class ShippingQueryHandler(BaseHandler[ShippingQuery], ABC):
    """
    Base class for shipping query handlers
    """

    @property
    def from_user(self) -> User:
        return self.event.from_user
