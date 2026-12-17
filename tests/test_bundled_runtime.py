"""Verify the shipped runtime does not require an external framework install."""

import ast
import importlib.metadata
import subprocess
import sys
from pathlib import Path

from packaging.requirements import Requirement

import riseonly


def test_no_external_framework_imports():
    allowed = sys.stdlib_module_names | {
        "riseonly",
        "aiofiles",
        "aiohttp",
        "aiohttp_socks",
        "annotationlib",
        "babel",
        "certifi",
        "cryptography",
        "magic_filter",
        "motor",
        "multidict",
        "pydantic",
        "pydantic_core",
        "pymongo",
        "pyuca",
        "redis",
        "typing_extensions",
        "uvloop",
        "yarl",
    }
    root = Path(riseonly.__file__).parent
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module or ""]
            else:
                continue
            assert all(name.split(".")[0] in allowed for name in names), path


def test_distribution_dependencies_are_standalone():
    requirements = importlib.metadata.requires("riseonly-sdk") or []
    allowed = {
        "aiofiles",
        "aiohttp",
        "certifi",
        "magic-filter",
        "pydantic",
        "typing-extensions",
        "pyuca",
        "redis",
        "motor",
        "pymongo",
        "pytest",
        "pytest-asyncio",
        "build",
        "ruff",
        "mypy",
        "fakeredis",
    }
    assert {Requirement(item).name for item in requirements} <= allowed
    root = Path(riseonly.__file__).parent
    license_text = (root / "_vendor/engine/LICENSE").read_text()
    assert "Alex Root Junior" in license_text
    assert "Permission is hereby granted" in license_text
    assert (root / "_vendor/NOTICE.json").is_file()


def test_import_and_fsm_with_external_framework_blocked():
    code = r"""
import asyncio
import importlib.abc
import sys

ALLOWED = sys.stdlib_module_names | {
    'riseonly', 'aiofiles', 'aiohttp', 'aiohappyeyeballs', 'aiosignal', 'async_timeout',
    'attr', 'attrs', 'certifi', 'magic_filter', 'pydantic', 'pydantic_core', 'pyuca',
    'typing_extensions', 'typing_inspection', 'annotated_types', 'frozenlist', 'multidict',
    'propcache', 'yarl', 'idna', 'brotli', 'brotlicffi', 'zstandard', 'compression',
}

class RejectExternalFramework(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] not in ALLOWED and not fullname.startswith('_sysconfigdata_'):
            raise ModuleNotFoundError('Undeclared runtime import: ' + fullname)
        return None

sys.meta_path.insert(0, RejectExternalFramework())
from riseonly import Bot, Dispatcher, Router
from riseonly.fsm.context import FSMContext
from riseonly.fsm.state import State, StatesGroup

class Form(StatesGroup):
    active = State()

async def main():
    dp = Dispatcher()
    router = Router()
    seen = []
    @router.message()
    async def handle(message, state: FSMContext):
        await state.set_state(Form.active)
        await state.update_data(text=message.text)
        seen.append(await state.get_state())
    dp.include_router(router)
    async with Bot('offline-test-token') as bot:
        await dp.feed_raw_update(bot, {'update_id': 1, 'message': {
            'message_id': 'm', 'date': 1, 'chat': {'id': 'c'},
            'from': {'id': 'u', 'first_name': 'U', 'is_bot': False}, 'text': 'test',
        }})
    await dp.fsm.close()
    assert seen == ['Form:active']
    assert Router.__module__.startswith('riseonly.')
    assert State.__module__.startswith('riseonly.')

asyncio.run(main())
"""
    subprocess.run(
        [sys.executable, "-I", "-c", code], check=True, capture_output=True, text=True, timeout=30
    )
