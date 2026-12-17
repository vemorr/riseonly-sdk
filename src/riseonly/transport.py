# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Fetch-compatible response and cooperative AbortSignal for asyncio."""

import asyncio
from typing import Any, Awaitable, Callable, Protocol

from ._support import dumps


class AbortSignal:
    def __init__(self):
        self._event = asyncio.Event()
        self.reason: Any = None

    @property
    def aborted(self) -> bool:
        return self._event.is_set()

    async def wait(self) -> None:
        await self._event.wait()


class AbortController:
    def __init__(self):
        self.signal = AbortSignal()

    def abort(self, reason: Any = None) -> None:
        if not self.signal.aborted:
            self.signal.reason = reason
            self.signal._event.set()


class FetchResponse(Protocol):
    status: int

    async def text(self) -> str: ...


class Response:
    """Small fetch response for custom transports and tests."""

    def __init__(self, body: str = "", status: int = 200):
        self.body = body
        self.status = status

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    async def text(self) -> str:
        return self.body

    @classmethod
    def json(cls, body: Any, status: int = 200) -> "Response":
        return cls(dumps(body), status)


Fetch = Callable[[str, dict[str, Any]], Awaitable[FetchResponse]]
