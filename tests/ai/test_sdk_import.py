from __future__ import annotations

import asyncio
import threading
from types import SimpleNamespace

from loushang.ai import sdk_import
from loushang.ai.api_registry import APIRegistry
from loushang.ai.protocols.anthropic_messages import AnthropicMessagesAdapter
from loushang.ai.provider_registry import ProviderRegistry


def test_selected_sdk_import_does_not_block_event_loop(monkeypatch) -> None:
    monkeypatch.delitem(sdk_import.sys.modules, "anthropic", raising=False)
    entered = threading.Event()
    release = threading.Event()
    calls: list[str] = []
    sdk = SimpleNamespace(AsyncAnthropic=object(), Omit=object())

    def import_module(name: str) -> object:
        calls.append(name)
        entered.set()
        assert release.wait(2)
        return sdk

    monkeypatch.setattr(sdk_import, "import_module", import_module)

    async def run() -> None:
        first = asyncio.create_task(sdk_import.load_sdk_symbols("anthropic-messages"))
        assert await asyncio.to_thread(entered.wait, 2)
        second = asyncio.create_task(sdk_import.load_sdk_symbols("anthropic-messages"))
        await asyncio.sleep(0)
        assert not first.done() and not second.done()
        release.set()
        assert await first == (sdk.AsyncAnthropic, sdk.Omit)
        assert await second == (sdk.AsyncAnthropic, sdk.Omit)

    try:
        asyncio.run(run())
    finally:
        release.set()
    assert calls == ["anthropic"]


def test_sdk_import_maps_both_openai_apis_and_skips_unknown(monkeypatch) -> None:
    monkeypatch.delitem(sdk_import.sys.modules, "openai", raising=False)
    calls: list[str] = []
    sdk = SimpleNamespace(AsyncOpenAI=object(), Omit=object())

    def import_module(name: str) -> object:
        calls.append(name)
        return sdk

    monkeypatch.setattr(sdk_import, "import_module", import_module)

    async def run() -> None:
        assert await sdk_import.load_sdk_symbols("openai-completions") == (
            sdk.AsyncOpenAI,
            sdk.Omit,
        )
        assert await sdk_import.load_sdk_symbols("openai-responses") == (
            sdk.AsyncOpenAI,
            sdk.Omit,
        )
        assert await sdk_import.load_sdk_symbols("plugin-api") is None

    asyncio.run(run())
    assert calls == ["openai", "openai"]


def test_loaded_sdk_symbols_are_available_without_thread_dispatch(monkeypatch) -> None:
    sdk = SimpleNamespace(AsyncOpenAI=object(), Omit=object())
    monkeypatch.setitem(sdk_import.sys.modules, "openai", sdk)

    def unexpected_import(name: str) -> object:
        raise AssertionError(f"unexpected import: {name}")

    monkeypatch.setattr(sdk_import, "import_module", unexpected_import)
    assert asyncio.run(sdk_import.load_sdk_symbols("openai-responses")) == (
        sdk.AsyncOpenAI,
        sdk.Omit,
    )


def test_builtin_sdk_selection_respects_the_registered_adapter(monkeypatch) -> None:
    registry = ProviderRegistry(APIRegistry())
    monkeypatch.setattr(
        "loushang.ai.provider_registry.get_default_provider_registry", lambda: registry,
    )
    choose = sdk_import.builtin_sdk_for_model
    model = SimpleNamespace(api="anthropic-messages", provider_id="selected")
    assert choose(None) is None
    assert choose(SimpleNamespace(api="custom-api", provider_id="selected")) is None
    assert choose(model) == ("anthropic-messages", "anthropic")

    registry.api_registry.register_api_adapter(AnthropicMessagesAdapter())
    assert choose(model) == ("anthropic-messages", "anthropic")
    assert choose(SimpleNamespace(api="openai-responses", provider_id="selected")) is None

    custom = SimpleNamespace(api="anthropic-messages", invoke_raw=lambda request: None)
    registry.register_provider_adapter("selected", "anthropic-messages", custom)
    assert choose(model) is None
    registry.api_registry.clear_api_adapters()
    registry.api_registry.register_api_adapter(custom)
    assert choose(SimpleNamespace(api="anthropic-messages", provider_id="other")) is None


def test_sdk_readiness_requires_a_complete_module(monkeypatch) -> None:
    module = SimpleNamespace(
        __spec__=SimpleNamespace(_initializing=True), AsyncOpenAI=object(), Omit=object(),
    )
    monkeypatch.setitem(sdk_import.sys.modules, "openai", module)
    assert not sdk_import.is_sdk_loaded("openai")
    module.__spec__._initializing = False
    assert sdk_import.is_sdk_loaded("openai")
    del module.Omit
    assert not sdk_import.is_sdk_loaded("openai")
