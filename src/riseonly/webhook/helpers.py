# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Telegram: @vemorr | Portfolio: https://vemorr.dev
"""Framework-independent webhook validation and dispatch."""

import hmac

from .._support import invoke, sdk_options
from ..constants import WEBHOOK_SECRET_HEADER


def parseWebhookUpdate(body):
    if not isinstance(body, (dict, list)):
        raise ValueError("webhook body must be an object")
    if not isinstance(body, dict) or type(body.get("update_id")) not in (int, float):
        raise ValueError("webhook body is missing update_id")
    return body


def verifyWebhookSecret(headers, secretToken=None):
    if not secretToken:
        return True
    received = next(
        (value for name, value in headers.items() if name.lower() == WEBHOOK_SECRET_HEADER), None
    )
    if isinstance(received, list):
        received = received[0] if received else None
    return isinstance(received, str) and hmac.compare_digest(
        received.encode(), secretToken.encode()
    )


def createWebhookHandler(options=None, **kwargs):
    config = sdk_options(options, **kwargs)

    async def notify(error):
        try:
            if config.get("onError"):
                await invoke(config["onError"], error)
        except Exception:
            pass

    async def handler(request):
        if not verifyWebhookSecret(request["headers"], config.get("secretToken")):
            return {"status": 401, "body": {"ok": False, "description": "invalid webhook secret"}}
        try:
            update = parseWebhookUpdate(request["body"])
        except Exception as error:
            await notify(error)
            return {"status": 400, "body": {"ok": False, "description": "invalid webhook payload"}}
        try:
            await invoke(config["onUpdate"], update)
            return {"status": 200, "body": {"ok": True}}
        except Exception as error:
            await notify(error)
            return {"status": 500, "body": {"ok": False, "description": "webhook handler failed"}}

    return handler


parse_webhook_update = parseWebhookUpdate
verify_webhook_secret = verifyWebhookSecret
create_webhook_handler = createWebhookHandler
__all__ = [
    "parseWebhookUpdate",
    "verifyWebhookSecret",
    "createWebhookHandler",
    "parse_webhook_update",
    "verify_webhook_secret",
    "create_webhook_handler",
]
