"""Default values for supported RiseOnly request parameters."""

from dataclasses import dataclass

from riseonly._vendor.engine.client.default import Default


@dataclass
class DefaultBotProperties:
    parse_mode: str | None = None
    disable_notification: bool | None = None


__all__ = ["Default", "DefaultBotProperties"]
