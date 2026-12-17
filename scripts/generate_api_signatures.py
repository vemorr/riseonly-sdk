"""Generate explicit public signatures from the validated request models.

Run after editing method fields. Generated Python stays visible to IDEs and inspect.
Community-driven RiseOnly SDK by vemorr. https://vemorr.dev
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METHODS = ROOT / "src/riseonly/methods/__init__.py"
BOT = ROOT / "src/riseonly/framework_bot.py"
MODELS = ROOT / "src/riseonly/types/models.py"
RETURNS = {
    "GetMe": "User",
    "GetStartLink": "str",
    "GetChat": "Chat",
    "GetUpdates": "list[Update]",
    "GetMyCommands": "list[BotCommand]",
    "GetMyName": "BotName",
    "GetMyDescription": "BotDescription",
    "UploadMedia": "UploadedMedia",
    "GetWebhookInfo": "WebhookInfo",
    "SetWebhook": "SetWebhookResult",
    "EditMessageText": "Message | bool",
    **{
        name: "Message"
        for name in (
            "SendMessage",
            "SendPhoto",
            "SendVideo",
            "SendAudio",
            "SendVoice",
            "SendDocument",
            "SendAnimation",
        )
    },
}


def fields(node):
    return [
        (n.target.id, ast.unparse(n.annotation), ast.unparse(n.value) if n.value else None)
        for n in node.body
        if isinstance(n, ast.AnnAssign) and not n.target.id.startswith("__")
    ]


def inputs(name, items):
    result = []
    for key, annotation, default in items:
        if key in ("photo", "video", "document", "audio", "voice", "animation"):
            annotation = "ProfilePhotoInput" if name == "SetMyProfilePhoto" else "MediaInput"
        elif key == "reply_markup":
            annotation = "ReplyMarkupInput | None"
        elif key == "scope":
            annotation = "CommandScopeInput | None"
        elif key == "commands":
            annotation = "Sequence[BotCommandInput]"
        elif key == "action":
            annotation = "ChatAction"
        elif key == "media_type":
            annotation = "UploadMediaType"
        elif key == "allowed_updates":
            annotation = "list[UpdateType] | None"
        result.append((key, annotation, default))
    return result


def signature(name, items, result, *, positional=(), async_=False):
    by_key = {x[0]: x for x in items}
    ordered = [by_key[k] for k in positional] + [x for x in items if x[0] not in positional]
    lines = [f"    {'async ' if async_ else ''}def {name}(", "        self,"]
    for i, (key, annotation, default) in enumerate(ordered):
        if i == len(positional):
            lines.append("        *,")
        lines.append(
            f"        {key}: {annotation}" + (f" = {default}" if default is not None else "") + ","
        )
    lines.append(f"    ) -> {result}:")
    return "\n".join(lines) + "\n"


def payload(items, indent="            "):
    return "".join(f'{indent}"{key}": {key},\n' for key, _, _ in items)


source = METHODS.read_text()
tree = ast.parse(source)
lines = source.splitlines(keepends=True)
base = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "RiseonlyMethod")
request_fields = fields(base)
classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name != "RiseonlyMethod"]
contracts = []
edits = []
for node in classes:
    own = fields(node)
    declaration = next(
        (
            n
            for n in node.body
            if isinstance(n, ast.Assign)
            and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id == "__api_method__"
        ),
        None,
    )
    if declaration is None:
        continue
    api = declaration.value.value
    result = RETURNS.get(node.name, "bool")
    contract = inputs(node.name, own + request_fields)
    contracts.append((node.name, api, contract, result))
    text = "".join(lines[node.lineno - 1 : node.end_lineno])
    text = re.sub(
        r"^class " + node.name + r"\([^\n]+\):",
        f"class {node.name}(RiseonlyMethod[{result}]):",
        text,
    )
    existing = next(
        (n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == "__init__"), None
    )
    if existing:
        text = text[: text.index("    def __init__(")]
    text = text.rstrip() + "\n\n" + signature("__init__", contract, "None")
    text += "        super().__init__(**{\n" + payload(contract) + "        })\n"
    edits.append((node.lineno - 1, node.end_lineno, text))
assert len(contracts) == 28, "Expected all 28 API methods before regenerating signatures"
for start, end, text in reversed(edits):
    lines[start:end] = [text]
METHODS.write_text("".join(lines))

source = BOT.read_text()
source = source[: source.index("    async def get_capabilities(")]
source += """    async def get_capabilities(self, signal: AbortSignal | None = None) -> Capabilities:
        return cast(Capabilities, await self.api.getCapabilities(signal))

"""
for name, api, items, result in contracts:
    own = [x[0] for x in items if x[0] not in {f[0] for f in request_fields}]
    positions = {
        "EditMessageText": ["text", "chat_id", "message_id", "inline_message_id"],
        "GetUpdates": ["offset", "limit", "timeout", "allowed_updates"],
        "SetMyCommands": ["commands", "scope", "language_code"],
        "GetMyCommands": ["scope", "language_code"],
        "DeleteMyCommands": ["scope", "language_code"],
        "AnswerCallbackQuery": ["callback_query_id", "text", "show_alert"],
        "DeleteWebhook": ["drop_pending_updates"],
        "GetStartLink": ["start_param"],
    }.get(name, [key for key, _, default in items if default is None])
    snake = re.sub(r"(?<!^)(?=[A-Z])", "_", api).lower()
    source += signature(snake, items, result, positional=positions, async_=True)
    source += (
        f'        """Call {api}; request_timeout is in seconds, timeout_ms in milliseconds."""\n'
    )
    source += (
        f"        return await self(_methods.{name}(\n"
        + "".join(f"            {key}={key},\n" for key, _, _ in items)
        + "        ))\n\n"
    )
BOT.write_text(source.rstrip() + "\n")

source = MODELS.read_text()
a = source.index("    def _send(")
b = source.index("\n\nclass CallbackQuery", a)
helper = """    def _send(self, method: str, payload: dict[str, Any], reply: bool = False) -> RiseonlyMethod[Any]:
        from ..methods import METHOD_CLASSES

        fields = {"chat_id": self.chat.id, **payload}
        if fields.get("message_thread_id") is None:
            fields["message_thread_id"] = self.message_thread_id
        if reply and fields.get("reply_to_message_id") is None:
            fields["reply_to_message_id"] = self.message_id
        return METHOD_CLASSES[method](**fields).as_(self.bot)

"""
lookup = {name: (api, items) for name, api, items, result in contracts}
for name in [
    "SendMessage",
    "SendPhoto",
    "SendVideo",
    "SendAudio",
    "SendVoice",
    "SendDocument",
    "SendAnimation",
]:
    api, items = lookup[name]
    items = [x for x in items if x[0] != "chat_id"]
    argument = "text" if name == "SendMessage" else name[4:].lower()
    for reply in [False, True]:
        method = ("reply" if reply else "answer") + (
            "" if name == "SendMessage" else "_" + argument
        )
        helper += signature(method, items, name, positional=[argument])
        helper += (
            f'        return cast("{name}", self._send("{api}", {{\n'
            + payload(items)
            + f"        }}, reply={reply}))\n\n"
        )
for method, name, excluded, positions in [
    ("edit_text", "EditMessageText", {"chat_id", "message_id", "inline_message_id"}, ["text"]),
    ("delete", "DeleteMessage", {"chat_id", "message_id"}, []),
]:
    _, items = lookup[name]
    items = [x for x in items if x[0] not in excluded]
    helper += signature(method, items, name, positional=positions)
    helper += f"        from ..methods import {name}\n\n"
    helper += (
        f"        return {name}(chat_id=self.chat.id, message_id=self.message_id,\n"
        + "".join(f"            {key}={key},\n" for key, _, _ in items)
        + "        ).as_(self.bot)\n\n"
    )
source = source[:a] + helper.rstrip() + source[b:]
a = source.index("    def answer(", source.index("class CallbackQuery"))
b = source.index("\n\nclass ChatMember", a)
_, items = lookup["AnswerCallbackQuery"]
items = [
    (k, t, "False" if k == "show_alert" else d) for k, t, d in items if k != "callback_query_id"
]
helper = signature("answer", items, "AnswerCallbackQuery", positional=["text", "show_alert"])
helper += (
    "        from ..methods import AnswerCallbackQuery\n\n        return AnswerCallbackQuery(callback_query_id=self.id,\n"
    + "".join(f"            {key}={key},\n" for key, _, _ in items)
    + "        ).as_(self.bot)"
)
MODELS.write_text(source[:a] + helper + source[b:])

# The low-level client accepts both an options dictionary and keyword options.
# All keyword keys are optional here because the dictionary may supply them.
wire_tree = ast.parse((ROOT / "src/riseonly/wire_types.py").read_text())
option_fields = {}
for node in wire_tree.body:
    if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Call):
        continue
    if not isinstance(node.value.func, ast.Name) or node.value.func.id != "TypedDict":
        continue
    name = node.targets[0].id
    if not name.endswith("Options"):
        continue
    option_fields[name] = [
        (key.value, value.slice.value)
        for key, value in zip(node.value.args[1].keys, node.value.args[1].values)
    ]

keyword_source = '''"""Typed keyword options for the dictionary-based client API.

Generated by scripts/generate_api_signatures.py from the wire declarations.
"""
from typing import Any, Literal
from typing_extensions import TypedDict
from .. import wire_types as wire
from ..transport import AbortSignal, Fetch

'''
for name, options in option_fields.items():
    keyword_source += f"\nclass {name}Keywords(TypedDict, total=False):\n"
    for key, annotation in options:
        annotation = re.sub(
            r"\b[A-Z]\w*\b",
            lambda m: (
                m[0]
                if m[0] in {"Any", "Literal", "None", "True", "False", "AbortSignal", "Fetch"}
                else "wire." + m[0]
            ),
            annotation,
        )
        keyword_source += f"    {key}: {annotation}\n"
        snake = re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()
        if snake != key:
            keyword_source += f"    {snake}: {annotation}\n"
keyword_source += (
    "\nclass StartLinkKeywords(RequestOptionsKeywords, total=False):\n    start_param: str | None\n"
)
(ROOT / "src/riseonly/client/_typing.py").write_text(keyword_source)
