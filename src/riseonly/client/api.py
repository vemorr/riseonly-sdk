# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Portfolio: https://vemorr.dev
"""Asynchronous Bot API client, preserving the original method names and payloads."""

from __future__ import annotations

import asyncio
from typing import Any, Self, cast

import aiohttp
from typing_extensions import Unpack

from .._support import UNSET, _Unset, dumps, invoke, loads, positive, sdk_options
from ..constants import CANONICAL_API_PREFIX, DEFAULT_API_BASE, IDEMPOTENCY_HEADER
from ..errors import (
    RiseonlyAbortError,
    RiseonlyError,
    RiseonlyNetworkError,
    RiseonlyResponseError,
    RiseonlyTimeoutError,
)
from ..transport import AbortController, AbortSignal, Fetch
from ..utils import serializeCommandScope
from ..wire_types import (
    AnswerCallbackQueryOptions,
    BotCommand,
    BotDescription,
    BotName,
    Capabilities,
    Chat,
    ClientOptions,
    DeleteMessageOptions,
    DeleteMyCommandsOptions,
    DeleteWebhookOptions,
    EditMessageTextOptions,
    GetChatOptions,
    GetMyCommandsOptions,
    GetUpdatesOptions,
    MediaInput,
    Message,
    RequestOptions,
    SendChatActionOptions,
    SendMediaOptions,
    SendMessageOptions,
    SetMyCommandsOptions,
    SetMyDescriptionOptions,
    SetMyNameOptions,
    SetMyProfilePhotoOptions,
    SetWebhookOptions,
    SetWebhookResult,
    Update,
    UploadedMedia,
    UploadMediaOptions,
    User,
    WebhookInfo,
)
from . import _typing as client_typing


def split_request_options(options):
    payload = dict(options or {})
    for camel, snake in (("requestId", "request_id"), ("timeoutMs", "timeout_ms")):
        if snake in payload:
            if camel in payload:
                raise TypeError(f"Specify only one of {camel} and {snake}")
            payload[camel] = payload.pop(snake)
    request = {
        key: payload.pop(key) for key in ("requestId", "signal", "timeoutMs") if key in payload
    }
    return request, payload


class ApiClient:
    def __init__(
        self,
        token: str,
        options: ClientOptions | None = None,
        **kwargs: Unpack[client_typing.ClientOptionsKeywords],
    ) -> None:
        if not token or not token.strip():
            raise ValueError("bot token is required")
        config = sdk_options(options, **kwargs)
        self.token = token.strip()
        self.baseUrl = config.get("baseUrl", DEFAULT_API_BASE).removesuffix("/")
        self.requestTimeoutMs = config.get("requestTimeoutMs", 60_000)
        positive(self.requestTimeoutMs, "requestTimeoutMs")
        self.useCompatibleEndpoint = config.get("useCompatibleEndpoint", False)
        self.fetchImpl: Fetch = config.get("fetch", self._default_fetch)
        if not callable(self.fetchImpl):
            raise ValueError("fetch must be callable")
        self._session: aiohttp.ClientSession | None = None
        self._closed = False

    @property
    def base_url(self):
        return self.baseUrl

    @property
    def request_timeout_ms(self):
        return self.requestTimeoutMs

    @property
    def use_compatible_endpoint(self):
        return self.useCompatibleEndpoint

    async def __aenter__(self) -> Self:
        if self._closed:
            raise RuntimeError("client is closed")
        return self

    async def __aexit__(self, *_):
        await self.close()

    async def close(self) -> None:
        self._closed = True
        if self._session is not None:
            await self._session.close()
            self._session = None

    async def _default_fetch(self, url, init):
        if self._session is None:
            self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None))
        return await self._session.request(
            init["method"],
            url,
            headers=init["headers"],
            data=init.get("body", "").encode("utf-8") or None,
        )

    async def _fetch_json(self, url, init, options=None):
        if self._closed:
            raise RuntimeError("client is closed")
        config = sdk_options(options)
        timeout_ms = config.get("timeoutMs")
        if timeout_ms is None:
            timeout_ms = self.requestTimeoutMs
        positive(timeout_ms, "timeoutMs")
        signal = config.get("signal")
        if signal is not None and signal.aborted:
            raise RiseonlyAbortError(cause=signal.reason)
        controller = AbortController()
        task = asyncio.create_task(
            invoke(self.fetchImpl, url, {**init, "signal": controller.signal})
        )
        abort_task = asyncio.create_task(signal.wait()) if signal is not None else None
        tasks = {task, abort_task} if abort_task is not None else {task}
        response = None
        try:
            done, _ = await asyncio.wait(
                tasks, timeout=timeout_ms / 1000, return_when=asyncio.FIRST_COMPLETED
            )
            if not done:
                controller.abort()
                raise RiseonlyTimeoutError()
            if signal is not None and signal.aborted:
                controller.abort(signal.reason)
                raise RiseonlyAbortError(cause=signal.reason)
            try:
                response = task.result()
            except Exception as error:
                raise RiseonlyNetworkError("network request failed", error) from error
        except asyncio.CancelledError:
            controller.abort()
            raise
        finally:
            for pending in tasks:
                if not pending.done():
                    pending.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            # A transport may finish at the same instant as cancellation.
            if (
                response is None
                and task.done()
                and not task.cancelled()
                and task.exception() is None
            ):
                abandoned = task.result()
                if isinstance(abandoned, aiohttp.ClientResponse):
                    abandoned.release()
        assert response is not None
        try:
            try:
                text = await response.text()
            except Exception as error:
                raise RiseonlyNetworkError(
                    "unable to read response body", error, response.status
                ) from error
            if not text:
                raise RiseonlyResponseError("Bot API returned an empty response", response.status)
            try:
                body = loads(text)
            except (ValueError, TypeError):
                raise RiseonlyResponseError(
                    "Bot API returned a non-JSON response", response.status, text[:4096]
                ) from None
            return response.status, body
        finally:
            if isinstance(response, aiohttp.ClientResponse):
                response.release()

    async def getCapabilities(self, signal: AbortSignal | None = None) -> Capabilities:
        status, body = await self._fetch_json(
            f"{self.baseUrl}{CANONICAL_API_PREFIX}/capabilities",
            {"method": "GET", "headers": {"Accept": "application/json"}},
            {"signal": signal},
        )
        if not 200 <= status < 300:
            raise RiseonlyResponseError(
                f"capabilities request failed with status {status}", status, dumps(body)[:4096]
            )
        if not isinstance(body, dict) or not isinstance(body.get("methods"), list):
            raise RiseonlyResponseError("capabilities response is invalid", status)
        return cast(Capabilities, body)

    async def callMethod(
        self,
        method: str,
        payload=None,
        options=None,
        **kwargs: Unpack[client_typing.RequestOptionsKeywords],
    ) -> Any:
        return (await self.request(method, payload, options, **kwargs))["result"]

    async def request(self, method: str, payload=None, options=None, **kwargs) -> dict:
        config = sdk_options(options, **kwargs)
        prefix = f"/bot{self.token}" if self.useCompatibleEndpoint else CANONICAL_API_PREFIX
        headers = {
            "Authorization": f"Bot {self.token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if config.get("requestId"):
            headers[IDEMPOTENCY_HEADER] = config["requestId"]
        status, body = await self._fetch_json(
            f"{self.baseUrl}{prefix}/{method}",
            {
                "method": "POST",
                "headers": headers,
                "body": dumps({} if payload is None else payload),
            },
            config,
        )
        if (
            isinstance(body, dict)
            and body.get("ok") is False
            and type(body.get("error_code")) in (int, float)
            and isinstance(body.get("description"), str)
        ):
            raise RiseonlyError.fromApiResponse(body)
        if not 200 <= status < 300:
            raise RiseonlyResponseError(
                f"Bot API request failed with status {status}", status, dumps(body)[:4096]
            )
        if not isinstance(body, dict) or body.get("ok") is not True or "result" not in body:
            raise RiseonlyResponseError("Bot API response envelope is invalid", status)
        return body

    async def _payload_call(self, method, options=None, **kwargs):
        request, payload = split_request_options({**(options or {}), **kwargs})
        if method in ("setMyCommands", "getMyCommands", "deleteMyCommands") and "scope" in payload:
            if payload["scope"] is UNSET:
                del payload["scope"]
            else:
                payload["scope"] = serializeCommandScope(payload["scope"])
        if method == "getUpdates" and request.get("timeoutMs") is None:
            request["timeoutMs"] = max(
                self.requestTimeoutMs, (payload.get("timeout") or 0) * 1000 + 5000
            )
        return await self.callMethod(method, payload, request)

    async def _send_media(self, method, field, media, options=None, **kwargs):
        if not isinstance(media, str):
            if not isinstance(media, dict) or not (media.get("file_id") or media.get("url")):
                raise ValueError("media requires file_id or url")
            media = {key: value for key, value in media.items() if type(value) in (str, int, float)}
        return await self._payload_call(method, {**(options or {}), **kwargs, field: media})

    async def getStartLink(
        self,
        startParam: str | None | _Unset = UNSET,
        options: RequestOptions | None = None,
        **kwargs: Unpack[client_typing.StartLinkKeywords],
    ) -> str:
        request_kwargs: dict[str, Any] = dict(kwargs)
        if "start_param" in request_kwargs:
            if startParam is not UNSET:
                raise TypeError("Specify only one start parameter")
            startParam = request_kwargs.pop("start_param")
        return await self.callMethod(
            "getStartLink", {"start_param": startParam}, options, **request_kwargs
        )

    async def getMe(
        self,
        options: RequestOptions | None = None,
        **kwargs: Unpack[client_typing.RequestOptionsKeywords],
    ) -> User:
        return await self.callMethod("getMe", {}, options, **kwargs)

    async def getWebhookInfo(
        self,
        options: RequestOptions | None = None,
        **kwargs: Unpack[client_typing.RequestOptionsKeywords],
    ) -> WebhookInfo:
        return await self.callMethod("getWebhookInfo", {}, options, **kwargs)

    async def getMyName(
        self,
        options: RequestOptions | None = None,
        **kwargs: Unpack[client_typing.RequestOptionsKeywords],
    ) -> BotName:
        return await self.callMethod("getMyName", {}, options, **kwargs)

    async def getMyDescription(
        self,
        options: RequestOptions | None = None,
        **kwargs: Unpack[client_typing.RequestOptionsKeywords],
    ) -> BotDescription:
        return await self.callMethod("getMyDescription", {}, options, **kwargs)

    async def removeMyProfilePhoto(
        self,
        options: RequestOptions | None = None,
        **kwargs: Unpack[client_typing.RequestOptionsKeywords],
    ) -> bool:
        return await self.callMethod("removeMyProfilePhoto", {}, options, **kwargs)

    async def sendMessage(
        self,
        options: SendMessageOptions | None = None,
        **kwargs: Unpack[client_typing.SendMessageOptionsKeywords],
    ) -> Message:
        return await self._payload_call("sendMessage", options, **kwargs)

    async def uploadMedia(
        self,
        options: UploadMediaOptions | None = None,
        **kwargs: Unpack[client_typing.UploadMediaOptionsKeywords],
    ) -> UploadedMedia:
        return await self._payload_call("uploadMedia", options, **kwargs)

    async def editMessageText(
        self,
        options: EditMessageTextOptions | None = None,
        **kwargs: Unpack[client_typing.EditMessageTextOptionsKeywords],
    ) -> Message:
        return await self._payload_call("editMessageText", options, **kwargs)

    async def deleteMessage(
        self,
        options: DeleteMessageOptions | None = None,
        **kwargs: Unpack[client_typing.DeleteMessageOptionsKeywords],
    ) -> bool:
        return await self._payload_call("deleteMessage", options, **kwargs)

    async def sendChatAction(
        self,
        options: SendChatActionOptions | None = None,
        **kwargs: Unpack[client_typing.SendChatActionOptionsKeywords],
    ) -> bool:
        return await self._payload_call("sendChatAction", options, **kwargs)

    async def getUpdates(
        self,
        options: GetUpdatesOptions | None = None,
        **kwargs: Unpack[client_typing.GetUpdatesOptionsKeywords],
    ) -> list[Update]:
        return await self._payload_call("getUpdates", options, **kwargs)

    async def setWebhook(
        self,
        options: SetWebhookOptions | None = None,
        **kwargs: Unpack[client_typing.SetWebhookOptionsKeywords],
    ) -> SetWebhookResult:
        return await self._payload_call("setWebhook", options, **kwargs)

    async def deleteWebhook(
        self,
        options: DeleteWebhookOptions | None = None,
        **kwargs: Unpack[client_typing.DeleteWebhookOptionsKeywords],
    ) -> bool:
        return await self._payload_call("deleteWebhook", options, **kwargs)

    async def setMyCommands(
        self,
        options: SetMyCommandsOptions | None = None,
        **kwargs: Unpack[client_typing.SetMyCommandsOptionsKeywords],
    ) -> bool:
        return await self._payload_call("setMyCommands", options, **kwargs)

    async def getMyCommands(
        self,
        options: GetMyCommandsOptions | None = None,
        **kwargs: Unpack[client_typing.GetMyCommandsOptionsKeywords],
    ) -> list[BotCommand]:
        return await self._payload_call("getMyCommands", options, **kwargs)

    async def deleteMyCommands(
        self,
        options: DeleteMyCommandsOptions | None = None,
        **kwargs: Unpack[client_typing.DeleteMyCommandsOptionsKeywords],
    ) -> bool:
        return await self._payload_call("deleteMyCommands", options, **kwargs)

    async def setMyName(
        self,
        options: SetMyNameOptions | None = None,
        **kwargs: Unpack[client_typing.SetMyNameOptionsKeywords],
    ) -> bool:
        return await self._payload_call("setMyName", options, **kwargs)

    async def setMyDescription(
        self,
        options: SetMyDescriptionOptions | None = None,
        **kwargs: Unpack[client_typing.SetMyDescriptionOptionsKeywords],
    ) -> bool:
        return await self._payload_call("setMyDescription", options, **kwargs)

    async def setMyProfilePhoto(
        self,
        options: SetMyProfilePhotoOptions | None = None,
        **kwargs: Unpack[client_typing.SetMyProfilePhotoOptionsKeywords],
    ) -> bool:
        return await self._payload_call("setMyProfilePhoto", options, **kwargs)

    async def answerCallbackQuery(
        self,
        options: AnswerCallbackQueryOptions | None = None,
        **kwargs: Unpack[client_typing.AnswerCallbackQueryOptionsKeywords],
    ) -> bool:
        return await self._payload_call("answerCallbackQuery", options, **kwargs)

    async def getChat(
        self,
        options: GetChatOptions | None = None,
        **kwargs: Unpack[client_typing.GetChatOptionsKeywords],
    ) -> Chat:
        return await self._payload_call("getChat", options, **kwargs)

    async def sendPhoto(
        self,
        photo: MediaInput,
        options: SendMediaOptions | None = None,
        **kwargs: Unpack[client_typing.SendMediaOptionsKeywords],
    ) -> Message:
        return await self._send_media("sendPhoto", "photo", photo, options, **kwargs)

    async def sendVideo(
        self,
        video: MediaInput,
        options: SendMediaOptions | None = None,
        **kwargs: Unpack[client_typing.SendMediaOptionsKeywords],
    ) -> Message:
        return await self._send_media("sendVideo", "video", video, options, **kwargs)

    async def sendDocument(
        self,
        document: MediaInput,
        options: SendMediaOptions | None = None,
        **kwargs: Unpack[client_typing.SendMediaOptionsKeywords],
    ) -> Message:
        return await self._send_media("sendDocument", "document", document, options, **kwargs)

    async def sendAudio(
        self,
        audio: MediaInput,
        options: SendMediaOptions | None = None,
        **kwargs: Unpack[client_typing.SendMediaOptionsKeywords],
    ) -> Message:
        return await self._send_media("sendAudio", "audio", audio, options, **kwargs)

    async def sendVoice(
        self,
        voice: MediaInput,
        options: SendMediaOptions | None = None,
        **kwargs: Unpack[client_typing.SendMediaOptionsKeywords],
    ) -> Message:
        return await self._send_media("sendVoice", "voice", voice, options, **kwargs)

    async def sendAnimation(
        self,
        animation: MediaInput,
        options: SendMediaOptions | None = None,
        **kwargs: Unpack[client_typing.SendMediaOptionsKeywords],
    ) -> Message:
        return await self._send_media("sendAnimation", "animation", animation, options, **kwargs)

    # Original camelCase API and statically discoverable Python aliases.
    get_capabilities = getCapabilities
    call_method = callMethod
    get_start_link = getStartLink
    get_me = getMe
    get_webhook_info = getWebhookInfo
    get_my_name = getMyName
    get_my_description = getMyDescription
    remove_my_profile_photo = removeMyProfilePhoto
    send_message = sendMessage
    upload_media = uploadMedia
    edit_message_text = editMessageText
    delete_message = deleteMessage
    send_chat_action = sendChatAction
    get_updates = getUpdates
    set_webhook = setWebhook
    delete_webhook = deleteWebhook
    set_my_commands = setMyCommands
    get_my_commands = getMyCommands
    delete_my_commands = deleteMyCommands
    set_my_name = setMyName
    set_my_description = setMyDescription
    set_my_profile_photo = setMyProfilePhoto
    answer_callback_query = answerCallbackQuery
    get_chat = getChat
    send_photo = sendPhoto
    send_video = sendVideo
    send_document = sendDocument
    send_audio = sendAudio
    send_voice = sendVoice
    send_animation = sendAnimation
