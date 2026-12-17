import json
import shutil
import subprocess
from pathlib import Path

import pytest

import riseonly
from riseonly import Response, RiseonlyBot, createWebhookHandler


@pytest.fixture
def oracle():
    if not shutil.which("node"):
        pytest.skip("Node.js is required for JavaScript compatibility tests")

    def run(cases):
        result = subprocess.run(
            ["node", str(Path(__file__).parent / "reference/oracle.mjs")],
            input=json.dumps(cases),
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
        return json.loads(result.stdout)

    return run


async def run_python(entry):
    calls = []
    try:
        if entry["kind"] == "exports":
            result = riseonly.__all__
        elif entry["kind"] == "utility":
            result = getattr(riseonly, entry["name"])(*entry["args"])
        elif entry["kind"] == "webhook":
            updates, errors = [], []

            def update(value):
                updates.append(value)
                if entry.get("fail"):
                    raise ValueError("handler failed")

            def error(value):
                errors.append(str(value))
                if entry.get("errorFail"):
                    raise ValueError("observer failed")

            handler = createWebhookHandler(
                secretToken=entry.get("secret"), onUpdate=update, onError=error
            )
            result = {
                "response": await handler(entry["request"]),
                "updates": updates,
                "errors": errors,
            }
        else:

            async def fetch(url, init):
                call = {"url": url, "method": init["method"], "headers": init["headers"]}
                if init.get("body"):
                    call["body"] = json.loads(init["body"])
                calls.append(call)
                responses = entry.get("responses", [])
                body = (
                    responses[len(calls) - 1]
                    if len(calls) <= len(responses)
                    else entry.get("response", {"ok": True, "result": {"value": 7}})
                )
                return Response(
                    body if isinstance(body, str) else json.dumps(body), entry.get("status", 200)
                )

            async with RiseonlyBot(
                " test.token ",
                {"baseUrl": "https://example.test/", **entry.get("options", {}), "fetch": fetch},
            ) as client:
                result = await getattr(client, entry["name"])(*entry.get("args", []))
        return {"result": result, "calls": calls}
    except Exception as exc:
        error = {"message": str(exc)}
        for field in ("code", "status", "retryAfter", "body"):
            if getattr(exc, field, None) is not None:
                error[field] = getattr(exc, field)
        return {"error": error, "calls": calls}
