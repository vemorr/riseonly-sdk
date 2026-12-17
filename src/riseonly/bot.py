# Community-driven RiseOnly SDK created by vemorr.
# RiseOnly: @vemorr | Portfolio: https://vemorr.dev
"""Event dispatcher, declarative setup, long polling and built-in webhooks."""

from __future__ import annotations

import asyncio
import math
import random
from typing import Any, Callable, cast

from aiohttp import web
from typing_extensions import Unpack

from ._support import UNSET, invoke, loads, positive, sdk_options
from .client import ApiClient
from .client._typing import BotOptionsKeywords
from .errors import RiseonlyAbortError, RiseonlyError
from .transport import AbortController
from .utils import parseCommand, serializeCommandScope
from .webhook import createWebhookHandler
from .wire_types import (
    BotOptions,
    GetMyCommandsOptions,
    SendMessageOptions,
    SetMyCommandsOptions,
    User,
)


def normalize_polling_options(value=None):
    options = {
        "interval": 1000,
        "retryInitialInterval": 1000,
        "retryMaxInterval": 30000,
        "timeout": 30,
        "limit": 100,
        "autoStart": value is True or isinstance(value, dict),
    }
    if isinstance(value, dict):
        options.update(sdk_options(value))
    initial = options["retryInitialInterval"]
    maximum = options["retryMaxInterval"]
    positive(initial, "retryInitialInterval")
    if (
        isinstance(maximum, bool)
        or not isinstance(maximum, (int, float))
        or not math.isfinite(maximum)
        or maximum < initial
    ):
        raise ValueError("retryMaxInterval must be greater than or equal to retryInitialInterval")
    return options


def polling_retry_delay(error, failures, options):
    if isinstance(error, RiseonlyError) and error.retryAfter is not None:
        return max(0, error.retryAfter * 1000)
    ceiling = min(
        options["retryMaxInterval"], options["retryInitialInterval"] * 2 ** min(failures, 30)
    )
    return math.floor(random.random() * (ceiling + 1))


async def sleep(ms, signal):
    if ms <= 0 or signal.aborted:
        await asyncio.sleep(0)
        return
    try:
        await asyncio.wait_for(signal.wait(), ms / 1000)
    except asyncio.TimeoutError:
        pass


class RiseonlyBot(ApiClient):
    def __init__(
        self, token: str, options: BotOptions | None = None, **kwargs: Unpack[BotOptionsKeywords]
    ) -> None:
        config = sdk_options(options, **kwargs)
        super().__init__(token, cast(Any, config))
        self._listeners: dict[str, list[Callable[..., Any]]] = {
            key: []
            for key in (
                "message",
                "edited_message",
                "callback_query",
                "my_chat_member",
                "chat_member",
                "update",
                "polling_error",
                "error",
            )
        }
        self._username = (config.get("username") or "").strip().removeprefix("@") or None
        self._bot_info_task: asyncio.Task[User] | None = None
        self._polling_options = normalize_polling_options(config.get("polling"))
        if "allowed_updates" in config:
            self._polling_options["allowed_updates"] = config["allowed_updates"]
        self._webhook_options = config.get("webhook") or {}
        self._polling = False
        self._polling_abort: AbortController | None = None
        self._polling_task: asyncio.Task | None = None
        self._offset: int | float = 0
        self._webhook_runner: web.AppRunner | None = None
        self._webhook_site: web.TCPSite | None = None
        self._webhook_lock = asyncio.Lock()
        self._autostart_task: asyncio.Task | None = None
        if self._polling_options["autoStart"]:
            # Python requires a running event loop to start background work.
            loop = asyncio.get_running_loop()
            self._autostart_task = loop.create_task(self.startPolling())

    def on(self, event, handler=None):
        if handler is None:

            def decorate(callback):
                self.on(event, callback)
                return callback

            return decorate
        self._listeners[event].append(handler)
        return self

    def off(self, event, handler):
        bucket = self._listeners[event]
        if handler in bucket:
            bucket.remove(handler)
        return self

    def once(self, event, handler=None):
        if handler is None:

            def decorate(callback):
                self.once(event, callback)
                return callback

            return decorate

        def wrapper(*args):
            self.off(event, wrapper)
            return handler(*args)

        return self.on(event, wrapper)

    def command(self, commands, handler=None):
        if handler is None:

            def decorate(callback):
                self.command(commands, callback)
                return callback

            return decorate
        accepted = {
            item.removeprefix("/").lower()
            for item in ([commands] if isinstance(commands, str) else commands)
        } - {""}

        async def dispatch(message, update):
            parsed = parseCommand(message.get("text"))
            if not parsed or parsed["command"] not in accepted:
                return
            if parsed["target"] is not None:
                own = self._username
                if own is None:
                    own = (await self.getBotInfo()).get("username")
                if own is None or own.lower() != parsed["target"].lower():
                    return
            await invoke(handler, message, update)

        return self.on("message", dispatch)

    async def getBotInfo(self, refresh=False):
        if refresh or self._bot_info_task is None:
            self._bot_info_task = asyncio.create_task(self.getMe())
        task = self._bot_info_task
        try:
            return await asyncio.shield(task)
        except Exception:
            if self._bot_info_task is task:
                self._bot_info_task = None
            raise

    def hears(self, trigger, handler=None):
        if handler is None:

            def decorate(callback):
                self.hears(trigger, callback)
                return callback

            return decorate

        async def dispatch(message, update):
            text = message.get("text")
            if text is None:
                return
            if isinstance(trigger, str):
                if text == trigger:
                    await invoke(handler, message, None, update)
            else:
                match = trigger.search(text)
                if match:
                    await invoke(handler, message, match, update)

        return self.on("message", dispatch)

    def action(self, trigger, handler=None):
        if handler is None:

            def decorate(callback):
                self.action(trigger, callback)
                return callback

            return decorate

        async def dispatch(query, update):
            data = query.get("data")
            if data is not None and (
                data == trigger if isinstance(trigger, str) else trigger.search(data)
            ):
                await invoke(handler, query, update)

        return self.on("callback_query", dispatch)

    def catch(self, handler):
        return self.on("error", handler)

    async def _emit_error(self, error):
        for listener in self._listeners["error"][:]:
            try:
                await invoke(listener, error)
            except Exception:
                pass

    async def _emit(self, event, *args):
        first_error = None
        for listener in self._listeners[event][:]:
            try:
                await invoke(listener, *args)
            except Exception as error:
                if first_error is None:
                    first_error = error
                if event != "error":
                    await self._emit_error(error)
        if first_error is not None:
            raise first_error

    async def processUpdate(self, update):
        await self._emit("update", update)
        for event in (
            "message",
            "edited_message",
            "callback_query",
            "my_chat_member",
            "chat_member",
        ):
            if event in update and update[event] is not None:
                await self._emit(event, update[event], update)

    async def reply(self, message, text, extra=None, **kwargs):
        payload = {
            "chat_id": message["chat"]["id"],
            "text": text,
            "reply_to_message_id": message["message_id"],
        }
        if message.get("message_thread_id"):
            payload["message_thread_id"] = message["message_thread_id"]
        return await self.sendMessage(
            cast(SendMessageOptions, {**payload, **(extra or {}), **kwargs})
        )

    async def answer(self, query, text=UNSET, showAlert=False, *, show_alert=None):
        if show_alert is not None:
            showAlert = show_alert
        return await self.answerCallbackQuery(
            {"callback_query_id": query["id"], "text": text, "show_alert": showAlert}
        )

    async def setup(self, options=None, **kwargs):
        config = sdk_options(options, **kwargs)
        sets = []
        if "commands" in config and config["commands"] is not None:
            sets.append(
                {
                    "commands": config["commands"],
                    "scope": config.get("commandScope", UNSET),
                    "languageCode": config.get("languageCode", UNSET),
                }
            )
        sets.extend(sdk_options(item) for item in config.get("commandSets", []))
        seen = set()
        for item in sets:
            scope = item.get("scope", UNSET)
            scope = "default" if scope is UNSET or scope is None else serializeCommandScope(scope)
            language = item.get("languageCode", "")
            language = "" if language is UNSET or language is None else language.strip().lower()
            key = (scope, language)
            if key in seen:
                raise ValueError(
                    f'setup() got two command lists for scope "{scope}" and language "{language or "any"}"'
                )
            seen.add(key)
        for field, getter, setter in (
            ("name", self.getMyName, self.setMyName),
            ("description", self.getMyDescription, self.setMyDescription),
        ):
            if field in config and (await getter()).get(field) != config[field]:
                await setter(**{field: config[field]})
        if "profilePhoto" in config:
            photo = config["profilePhoto"]
            desired_url = photo if isinstance(photo, str) else photo["url"]
            if (await self.getMe()).get("avatar_url") != desired_url:
                await self.setMyProfilePhoto({"photo": photo})
        for item in sets:
            query = {
                key: value
                for key, value in (
                    ("scope", item.get("scope", UNSET)),
                    ("language_code", item.get("languageCode", UNSET)),
                )
                if value is not UNSET
            }
            current = await self.getMyCommands(cast(GetMyCommandsOptions, query))

            def comparable(commands):
                return [(entry.get("command"), entry.get("description")) for entry in commands]

            if comparable(current) != comparable(item["commands"]):
                await self.setMyCommands(
                    cast(SetMyCommandsOptions, {**query, "commands": item["commands"]})
                )
        if config.get("webhook") is False:
            webhook_info = await self.getWebhookInfo()
            if webhook_info.get("url") or webhook_info.get("enabled"):
                await self.deleteWebhook()
        elif isinstance(config.get("webhook"), dict):
            await self.setWebhook(config["webhook"])

    async def startPolling(self, options=None, **kwargs):
        if self._polling:
            return
        if self._closed:
            raise RuntimeError("client is closed")
        self._polling_options = normalize_polling_options(
            {**self._polling_options, **sdk_options(options, **kwargs), "autoStart": True}
        )
        self._polling = True
        self._polling_abort = AbortController()
        self._polling_task = asyncio.create_task(self._poll_loop())

    async def stopPolling(self):
        if self._autostart_task is not None:
            autostart, self._autostart_task = self._autostart_task, None
            if autostart is not asyncio.current_task():
                await autostart
        self._polling = False
        if self._polling_abort is not None:
            self._polling_abort.abort()
        task = self._polling_task
        if task is not None and task is not asyncio.current_task():
            await task
        if self._polling_task is task:
            self._polling_abort = None
            self._polling_task = None

    async def _poll_loop(self):
        failures = 0
        assert self._polling_abort is not None
        signal = self._polling_abort.signal
        while self._polling:
            try:
                updates = await self.getUpdates(
                    {
                        "offset": self._offset,
                        "timeout": self._polling_options["timeout"],
                        "limit": self._polling_options["limit"],
                        "allowed_updates": self._polling_options.get("allowed_updates", UNSET),
                        "signal": signal,
                    }
                )
                processed = 0
                for update in updates:
                    if update["update_id"] < self._offset:
                        continue
                    await self.processUpdate(update)
                    self._offset = max(self._offset, update["update_id"] + 1)
                    processed += 1
                failures = 0
                if processed == 0:
                    await sleep(self._polling_options["interval"], signal)
                else:
                    await asyncio.sleep(0)
            except Exception as error:
                if not self._polling or isinstance(error, RiseonlyAbortError):
                    return
                try:
                    await self._emit("polling_error", error)
                except Exception:
                    pass
                delay = polling_retry_delay(error, failures, self._polling_options)
                failures += 1
                await sleep(delay, signal)

    async def launch(self, options=None, **kwargs):
        await self.startPolling(options, **kwargs)

    async def stop(self):
        await self.stopPolling()
        await self.stopWebhook()

    async def close(self):
        await self.stop()
        if self._bot_info_task is not None:
            if not self._bot_info_task.done():
                self._bot_info_task.cancel()
            await asyncio.gather(self._bot_info_task, return_exceptions=True)
        await super().close()

    async def startWebhook(self, options=None, **kwargs):
        config = {**sdk_options(self._webhook_options), **sdk_options(options, **kwargs)}
        path = config.get("path", "/")
        if not path.startswith("/"):
            raise ValueError("webhook path must start with /")
        maximum = config.get("maxBodyBytes", 1024 * 1024)
        positive(maximum, "maxBodyBytes")
        handler = createWebhookHandler(
            secretToken=config.get("secretToken"),
            onUpdate=self.processUpdate,
            onError=lambda error: self._emit("error", error),
        )

        async def receive(request):
            if request.method != "POST" or request.raw_path.split("?")[0] != path:
                return web.json_response({"ok": False}, status=404)
            try:
                chunks = bytearray()
                async for chunk in request.content.iter_chunked(65536):
                    if len(chunks) + len(chunk) > maximum:
                        raise web.HTTPRequestEntityTooLarge(
                            max_size=maximum, actual_size=len(chunks) + len(chunk)
                        )
                    chunks.extend(chunk)
                body = loads(chunks.decode("utf-8", errors="replace")) if chunks else {}
                result = await handler({"headers": dict(request.headers), "body": body})
                return web.json_response(result.get("body"), status=result["status"])
            except Exception as error:
                await self._emit_error(error)
                status = 413 if isinstance(error, web.HTTPRequestEntityTooLarge) else 500
                return web.json_response({"ok": False}, status=status)

        async with self._webhook_lock:
            if self._webhook_runner is not None:
                return
            if self._closed:
                raise RuntimeError("client is closed")
            app = web.Application()
            app.router.add_route("*", "/{tail:.*}", receive)
            runner = web.AppRunner(app)
            await runner.setup()
            try:
                site = web.TCPSite(runner, config.get("host", "0.0.0.0"), config.get("port", 3000))
                await site.start()
            except BaseException:
                await runner.cleanup()
                raise
            self._webhook_options = config
            self._webhook_runner = runner
            self._webhook_site = site

    @property
    def webhook_addresses(self):
        """Bound (host, port) addresses; useful when port=0 selects an available port."""
        return list(self._webhook_runner.addresses) if self._webhook_runner else []

    async def stopWebhook(self):
        async with self._webhook_lock:
            runner, self._webhook_runner = self._webhook_runner, None
            self._webhook_site = None
            if runner is not None:
                await runner.cleanup()

    # Original camelCase API and statically discoverable Python aliases.
    get_bot_info = getBotInfo
    process_update = processUpdate
    start_polling = startPolling
    stop_polling = stopPolling
    start_webhook = startWebhook
    stop_webhook = stopWebhook
