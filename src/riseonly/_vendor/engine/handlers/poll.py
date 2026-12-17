from abc import ABC

from riseonly._vendor.engine.handlers import BaseHandler
from riseonly._vendor.engine.types import Poll, PollOption


class PollHandler(BaseHandler[Poll], ABC):
    """
    Base class for poll handlers
    """

    @property
    def question(self) -> str:
        return self.event.question

    @property
    def options(self) -> list[PollOption]:
        return self.event.options
