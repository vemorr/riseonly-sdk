# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Community-driven RiseOnly SDK by vemorr: built-in routing integration."""

from riseonly._vendor.engine.dispatcher.router import Router

from .dispatcher import Dispatcher

__all__ = ["Dispatcher", "Router"]
