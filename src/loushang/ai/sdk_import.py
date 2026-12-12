"""Keep first-use SDK imports off the caller's event loop."""

from __future__ import annotations

import asyncio
import sys
from importlib import import_module
from threading import Lock
from types import ModuleType
from typing import Any, NamedTuple


class _BuiltinSdk(NamedTuple):
    package: str
    adapter_module: str
    adapter_name: str


_BUILTIN_SDKS = {
    "anthropic-messages": _BuiltinSdk(
        "anthropic", "loushang.ai.protocols.anthropic_messages", "AnthropicMessagesAdapter",
    ),
    "openai-completions": _BuiltinSdk(
        "openai", "loushang.ai.protocols.openai_chat_completions", "OpenAIChatCompletionsAdapter",
    ),
    "openai-responses": _BuiltinSdk(
        "openai", "loushang.ai.protocols.openai_responses", "OpenAIResponsesAdapter",
    ),
}
_inflight: dict[tuple[asyncio.AbstractEventLoop, str], asyncio.Task[Any]] = {}
_lock = Lock()


def sdk_package_for_api(api: str) -> str | None:
    """Return only the SDK used by a built-in API adapter."""

    sdk = _BUILTIN_SDKS.get(api)
    return None if sdk is None else sdk.package


def builtin_sdk_for_model(model: object) -> tuple[str, str] | None:
    """Select prewarming only when the model resolves to its built-in adapter."""
    api = getattr(model, "api", None)
    provider = getattr(model, "provider_id", None)
    if not isinstance(api, str) or not isinstance(provider, str):
        return None
    sdk = _BUILTIN_SDKS.get(api)
    if sdk is None:
        return None
    from loushang.ai.provider_registry import get_default_provider_registry

    registry = get_default_provider_registry()
    if registry.get_provider_adapter(provider, api) is not None:
        return None
    try:
        adapter = registry.api_registry.get_api_adapter(api)
    except KeyError:
        # The first request installs the built-ins when the registry is empty.
        return (api, sdk.package) if not registry.api_registry.list_api_adapters() else None
    adapter_type = type(adapter)
    if (adapter_type.__module__, adapter_type.__name__) != (sdk.adapter_module, sdk.adapter_name):
        return None
    return api, sdk.package


def _constructor_name(package: str) -> str:
    return "AsyncAnthropic" if package == "anthropic" else "AsyncOpenAI"


def _ready_sdk_module(package: str, constructor_name: str) -> ModuleType | None:
    module = sys.modules.get(package)
    if (
        module is not None
        and not getattr(getattr(module, "__spec__", None), "_initializing", False)
        and hasattr(module, constructor_name)
        and hasattr(module, "Omit")
    ):
        return module
    return None


def is_sdk_loaded(package: str) -> bool:
    """Require both exported symbols and a completed Python module import."""
    return _ready_sdk_module(package, _constructor_name(package)) is not None


async def load_sdk_symbols(api: str) -> tuple[Any, Any] | None:
    """Share an in-flight import without letting caller cancellation stop it."""

    package = sdk_package_for_api(api)
    if package is None:
        return None
    constructor_name = _constructor_name(package)
    loaded = _ready_sdk_module(package, constructor_name)
    if loaded is not None:
        return getattr(loaded, constructor_name), loaded.Omit
    loop = asyncio.get_running_loop()
    key = (loop, package)
    with _lock:
        task = _inflight.get(key)
        if task is None:
            task = loop.create_task(asyncio.to_thread(import_module, package))
            _inflight[key] = task
            task.add_done_callback(lambda finished: _forget(key, finished))
    module = await asyncio.shield(task)
    return getattr(module, constructor_name), module.Omit


def _forget(
    key: tuple[asyncio.AbstractEventLoop, str], task: asyncio.Task[Any]
) -> None:
    # A cancelled prewarm may be the last waiter for a failing import.
    if not task.cancelled():
        task.exception()
    with _lock:
        if _inflight.get(key) is task:
            del _inflight[key]


__all__ = ["builtin_sdk_for_model", "is_sdk_loaded", "load_sdk_symbols", "sdk_package_for_api"]
