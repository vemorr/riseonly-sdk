# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""API, transport, timeout, cancellation and response errors."""

from typing import Any


class RiseonlyError(Exception):
    def __init__(
        self, message: str, code: int, retryAfter: float | None = None, response: Any = None
    ):
        super().__init__(message)
        self.message = message
        self.name = type(self).__name__
        self.code = code
        self.retryAfter = retryAfter
        self.response = response

    @property
    def retry_after(self) -> float | None:
        return self.retryAfter

    @classmethod
    def fromApiResponse(cls, body: dict[str, Any]) -> "RiseonlyError":
        return cls(
            body["description"],
            body["error_code"],
            (body.get("parameters") or {}).get("retry_after"),
            body,
        )

    from_api_response = fromApiResponse


class RiseonlyNetworkError(RiseonlyError):
    def __init__(self, message: str, cause: Any = None, code: int = 0):
        super().__init__(message, code)
        self.cause = cause


class RiseonlyTimeoutError(RiseonlyNetworkError):
    def __init__(self, message: str = "Request timed out"):
        super().__init__(message, code=408)


class RiseonlyAbortError(RiseonlyNetworkError):
    def __init__(self, message: str = "Request was aborted", cause: Any = None):
        super().__init__(message, cause, 499)


class RiseonlyResponseError(RiseonlyNetworkError):
    def __init__(self, message: str, status: int, body: str | None = None):
        super().__init__(message, code=status)
        self.status = status
        self.body = body
