import asyncio
import json
import re

import aiohttp
import pytest
from aiohttp import web

from riseonly import (
    WEBHOOK_SECRET_HEADER,
    AbortController,
    ApiClient,
    Response,
    RiseonlyAbortError,
    RiseonlyBot,
    RiseonlyError,
    RiseonlyNetworkError,
    RiseonlyTimeoutError,
)
from riseonly.bot import normalize_polling_options, polling_retry_delay


def message_update(number=1, text="hello"):
    return {
        "update_id": number,
        "message": {"message_id": str(number), "date": 1, "chat": {"id": "c"}, "text": text},
    }


async def pending_fetch(url, init):
    await init["signal"].wait()
    raise RuntimeError("aborted")


async def test_timeout_abort_and_native_task_cancellation():
    async with ApiClient("t", fetch=pending_fetch, request_timeout_ms=10) as client:
        with pytest.raises(RiseonlyTimeoutError) as caught:
            await client.get_me()
        assert caught.value.code == 408
        controller = AbortController()
        task = asyncio.create_task(client.get_me(signal=controller.signal, timeout_ms=1000))
        await asyncio.sleep(0)
        controller.abort("reason")
        with pytest.raises(RiseonlyAbortError) as caught:
            await task
        assert caught.value.code == 499 and caught.value.cause == "reason"
        with pytest.raises(RiseonlyAbortError):
            await client.get_me(signal=controller.signal)
        task = asyncio.create_task(client.get_me(timeout_ms=1000))
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task


async def test_network_and_body_read_errors():
    async def broken(url, init):
        raise OSError("offline")

    async with ApiClient("t", fetch=broken) as client:
        with pytest.raises(RiseonlyNetworkError) as caught:
            await client.getMe()
        assert isinstance(caught.value.cause, OSError)
        assert caught.value.code == 0

    class BrokenResponse:
        status = 502

        async def text(self):
            raise OSError("body closed")

    async with ApiClient("t", fetch=lambda *_: BrokenResponse()) as client:
        with pytest.raises(RiseonlyNetworkError, match="unable to read") as caught:
            await client.getMe()
        assert caught.value.code == 502


@pytest.mark.parametrize("value", [0, -1, float("inf"), float("nan"), True])
async def test_invalid_timeouts(value):
    with pytest.raises(ValueError):
        ApiClient("token", requestTimeoutMs=value)
    async with ApiClient("token") as client:
        with pytest.raises(ValueError):
            await client.getMe(timeoutMs=value)


async def test_real_http_transport_payload_headers_and_close():
    seen = []

    async def route(request):
        seen.append((request.path, dict(request.headers), await request.json()))
        return web.json_response({"ok": True, "result": {"text": "Привет"}})

    app = web.Application()
    app.router.add_post("/api/bot/v1/sendMessage", route)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    try:
        async with ApiClient(
            " t ", base_url=f"http://127.0.0.1:{runner.addresses[0][1]}"
        ) as client:
            result = await client.send_message(chat_id="c", text="Привет", request_id="unique")
            session = client._session
            assert result["text"] == "Привет"
        assert session.closed
        path, headers, body = seen[0]
        assert headers["Authorization"] == "Bot t"
        assert {k.lower(): v for k, v in headers.items()}["x-request-id"] == "unique"
        assert body == {"chat_id": "c", "text": "Привет"}
        with pytest.raises(RuntimeError, match="closed"):
            await client.getMe()
    finally:
        await runner.cleanup()


async def test_long_poll_timeout_budget(monkeypatch):
    captured = []

    async def fetch(url, init, options):
        captured.append(options)
        return 200, {"ok": True, "result": []}

    async with ApiClient("t", requestTimeoutMs=100) as client:
        monkeypatch.setattr(client, "_fetch_json", fetch)
        await client.getUpdates(timeout=90)
        await client.getUpdates(timeout=90, timeoutMs=50)
    assert captured[0]["timeoutMs"] == 95000
    assert captured[1]["timeoutMs"] == 50


async def test_event_order_once_off_and_error_isolation():
    seen = []
    async with RiseonlyBot("t") as bot:

        def removed(*args):
            seen.append("removed")

        bot.on("message", removed).off("message", removed)
        bot.on("update", lambda *_: seen.append("update"))
        bot.once("message", lambda *_: seen.append("once"))
        bot.on("message", lambda *_: seen.append("message"))
        await bot.processUpdate(message_update())
        await bot.processUpdate(message_update(2))
        assert seen == ["update", "once", "message", "update", "message"]

        def fail(*args):
            raise ValueError("first")

        def error_fail(error):
            seen.append(str(error))
            raise RuntimeError("ignored")

        bot.on("message", fail)
        bot.on("message", lambda *_: seen.append("after failure"))
        bot.catch(error_fail)
        with pytest.raises(ValueError, match="first"):
            await bot.processUpdate(message_update(3))
        assert seen[-2:] == ["first", "after failure"]


async def test_commands_hears_actions_and_cached_username():
    calls, seen = [], []

    async def fetch(url, init):
        calls.append(url)
        return Response.json({"ok": True, "result": {"username": "DiceBot"}})

    async with RiseonlyBot("t", fetch=fetch) as bot:

        @bot.command(["roll", "/start"])
        async def command(message, update):
            seen.append(message["text"])

        @bot.hears(re.compile("music", re.I))
        def hears(message, match, update):
            seen.append(match.group())

        @bot.action(re.compile("^track:"))
        def action(query, update):
            seen.append(query["data"])

        for text in ["/roll", "/roll@dicebot 2d6", "/roll@OtherBot", "/start@DiceBot", "Music now"]:
            await bot.processUpdate(message_update(text=text))
        await bot.processUpdate({"update_id": 10, "callback_query": {"id": "q", "data": "track:1"}})
        assert seen == ["/roll", "/roll@dicebot 2d6", "/start@DiceBot", "Music", "track:1"]
        assert len(calls) == 1
        await asyncio.gather(bot.getBotInfo(), bot.getBotInfo())
        assert len(calls) == 1
        await bot.getBotInfo(True)
        assert len(calls) == 2


async def test_profile_cache_retries_failure_and_configured_username():
    calls = 0

    async def fetch(url, init):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise OSError("offline")
        return Response.json({"ok": True, "result": {"username": "Bot"}})

    async with RiseonlyBot("t", fetch=fetch, username=" @Bot ") as bot:
        seen = []
        bot.command("start", lambda *_: seen.append(True))
        await bot.processUpdate(message_update(text="/start@bot"))
        assert seen == [True] and calls == 0
        with pytest.raises(RiseonlyNetworkError):
            await bot.getBotInfo()
        await bot.getBotInfo()
        await bot.getBotInfo()
        assert calls == 2


async def test_membership_and_other_update_events():
    seen = []
    async with RiseonlyBot("t") as bot:
        for event in ("edited_message", "callback_query", "my_chat_member", "chat_member"):
            bot.on(event, lambda value, update, event=event: seen.append(event))
        await bot.processUpdate(
            {
                "update_id": 1,
                "edited_message": {},
                "callback_query": {},
                "my_chat_member": {},
                "chat_member": {},
            }
        )
    assert seen == ["edited_message", "callback_query", "my_chat_member", "chat_member"]


async def test_polling_replays_failed_update_advances_only_on_success():
    offsets, handled, errors = [], [], []
    complete = asyncio.Event()

    async def fetch(url, init):
        body = json.loads(init["body"])
        offsets.append(body["offset"])
        updates = [message_update(1), message_update(2)] if body["offset"] < 3 else []
        if body["offset"] == 3:
            complete.set()
        return Response.json({"ok": True, "result": updates})

    async with RiseonlyBot("t", fetch=fetch) as bot:

        def handle(message, update):
            handled.append(update["update_id"])
            if handled == [1, 2]:
                raise ValueError("retry second update")

        bot.on("message", handle)
        bot.on("polling_error", lambda error: errors.append(error))
        await bot.startPolling(timeout=0, interval=1, retryInitialInterval=1, retryMaxInterval=1)
        await asyncio.wait_for(complete.wait(), 1)
        await bot.stopPolling()
        assert offsets[:3] == [0, 2, 3]
        assert handled == [1, 2, 2]
        assert len(errors) == 1


async def test_polling_stop_aborts_pending_request_and_retry_delay():
    started = asyncio.Event()

    async def fetch(url, init):
        started.set()
        return await pending_fetch(url, init)

    async with RiseonlyBot("t", fetch=fetch) as bot:
        await bot.startPolling()
        await asyncio.wait_for(started.wait(), 1)
        await asyncio.wait_for(bot.stopPolling(), 1)
        assert not bot._polling
    started.clear()

    async def limited(url, init):
        return Response.json(
            {
                "ok": False,
                "error_code": 429,
                "description": "limited",
                "parameters": {"retry_after": 100},
            }
        )

    async with RiseonlyBot("t", fetch=limited) as bot:
        bot.on("polling_error", lambda *_: started.set())
        await bot.startPolling()
        await asyncio.wait_for(started.wait(), 1)
        await asyncio.wait_for(bot.stopPolling(), 1)


def test_backoff_bounds_and_retry_after(monkeypatch):
    options = normalize_polling_options({"retryInitialInterval": 1000, "retryMaxInterval": 4000})
    monkeypatch.setattr("riseonly.bot.random.random", lambda: 0.999999)
    assert [polling_retry_delay(ValueError(), i, options) for i in range(5)] == [
        1000,
        2000,
        4000,
        4000,
        4000,
    ]
    assert polling_retry_delay(RiseonlyError("limit", 429, 12), 10, options) == 12000
    assert polling_retry_delay(RiseonlyError("limit", 429, -1), 0, options) == 0
    for invalid in [
        {"retryInitialInterval": 0},
        {"retryMaxInterval": 1},
        {"retryMaxInterval": float("nan")},
    ]:
        with pytest.raises(ValueError):
            normalize_polling_options(invalid)


async def test_autostart_then_immediate_stop():
    async with RiseonlyBot("t", polling=True, fetch=pending_fetch) as bot:
        await asyncio.wait_for(bot.stop(), 1)
        assert not bot._polling


async def test_webhook_http_contract_size_limit_and_restart():
    seen, errors = [], []
    async with RiseonlyBot("t") as bot:
        bot.on("message", lambda *args: seen.append(args))
        bot.catch(lambda error: errors.append(error))
        await bot.start_webhook(
            host="127.0.0.1", port=0, path="/hook", secret_token="s", max_body_bytes=512
        )
        url = f"http://127.0.0.1:{bot.webhook_addresses[0][1]}/hook"
        headers = {WEBHOOK_SECRET_HEADER: "s"}
        async with aiohttp.ClientSession() as session:
            for method, target, kwargs, status in [
                ("post", url + "?v=1", {"json": message_update(), "headers": headers}, 200),
                ("get", url, {}, 404),
                ("post", url + "/wrong", {}, 404),
                ("post", url, {"json": message_update()}, 401),
                ("post", url, {"json": {}, "headers": headers}, 400),
                ("post", url, {"data": "{bad", "headers": headers}, 500),
                (
                    "post",
                    url,
                    {"json": {"update_id": 2, "data": "x" * 1024}, "headers": headers},
                    413,
                ),
            ]:
                async with getattr(session, method)(target, **kwargs) as response:
                    assert response.status == status
                    assert isinstance(await response.json(), dict)
            assert len(seen) == 1

            def fail(*args):
                raise ValueError("failed")

            bot.on("message", fail)
            async with session.post(url, json=message_update(), headers=headers) as response:
                assert response.status == 500
        await bot.stopWebhook()
        assert bot.webhook_addresses == []
        await bot.startWebhook(host="127.0.0.1", port=0)
        assert bot.webhook_addresses
    assert len(errors) >= 3


async def test_webhook_exact_body_limit_and_bind_failure_recovery():
    async with RiseonlyBot("t") as first, RiseonlyBot("t") as second:
        await first.startWebhook(host="127.0.0.1", port=0, maxBodyBytes=16)
        port = first.webhook_addresses[0][1]
        with pytest.raises(OSError):
            await second.startWebhook(host="127.0.0.1", port=port)
        await second.startWebhook(host="127.0.0.1", port=0)
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"http://127.0.0.1:{port}/", data='{"update_id":1}'
            ) as response:
                assert response.status == 200
            async with session.post(
                f"http://127.0.0.1:{port}/", data='{"update_id":12}'
            ) as response:
                assert response.status == 200
            async with session.post(
                f"http://127.0.0.1:{port}/", data='{"update_id":123}'
            ) as response:
                assert response.status == 413


@pytest.mark.parametrize("stop_method", ["stopPolling", "stop"])
async def test_stop_polling_from_handler(stop_method):
    stopped = asyncio.Event()

    async def fetch(url, init):
        return Response.json({"ok": True, "result": [message_update()]})

    async with RiseonlyBot("t", fetch=fetch) as bot:

        async def handle(*args):
            await getattr(bot, stop_method)()
            stopped.set()

        bot.on("message", handle)
        await bot.startPolling()
        await asyncio.wait_for(stopped.wait(), 1)
