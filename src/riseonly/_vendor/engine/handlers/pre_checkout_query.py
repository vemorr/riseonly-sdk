from abc import ABC

from riseonly._vendor.engine.handlers import BaseHandler
from riseonly._vendor.engine.types import PreCheckoutQuery, User


class PreCheckoutQueryHandler(BaseHandler[PreCheckoutQuery], ABC):
    """
    Base class for pre-checkout handlers
    """

    @property
    def from_user(self) -> User:
        return self.event.from_user
