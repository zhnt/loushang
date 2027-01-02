from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from loushang.ai.model import (
    AnthropicMessagesConfig,
    ModelRegistry,
    OpenAICompletionsConfig,
    OpenAIResponsesConfig,
    load_builtin_model_registry,
    load_model_registry_from_file,
)
from loushang.ai.model.loader import validate_model_registry_raw

REPO_ROOT = Path(__file__).resolve().parents[2]
CURATED_CATALOG_PATH = REPO_ROOT / "src/loushang/ai/model/models.json"


def _load_curated_raw() -> dict[str, Any]:
    return json.loads(CURATED_CATALOG_PATH.read_text(encoding="utf-8"))


def _load_curated_registry() -> ModelRegistry:
    return load_model_registry_from_file(CURATED_CATALOG_PATH)


def test_curated_catalog_loads_runtime_models_json() -> None:
    raw = _load_curated_raw()

    assert "schemaVersion" not in raw
    validate_model_registry_raw(raw)
    assert [provider.id for provider in _load_curated_registry().list_providers()] == [
        "anthropic",
        "baidu-qianfan",
        "dashscope",
        "deepseek",
        "kimi-code",
        "minimax",
        "moonshot",
        "openai",
        "stepfun",
        "tencent-hunyuan",
        "volcano-ark",
        "zai",
    ]


def test_default_builtin_catalog_matches_curated_catalog() -> None:
    registry = load_builtin_model_registry()
    curated = _load_curated_registry()

    assert [provider.id for provider in registry.list_providers()] == [
        provider.id for provider in curated.list_providers()
    ]
    assert [
        (endpoint.provider_id, endpoint.id) for endpoint in registry.list_endpoints()
    ] == [(endpoint.provider_id, endpoint.id) for endpoint in curated.list_endpoints()]
    assert [
        (model.provider_id, model.endpoint_id, model.id)
        for model in registry.list_models()
    ] == [
        (model.provider_id, model.endpoint_id, model.id)
        for model in curated.list_models()
    ]


def test_curated_catalog_tracks_current_primary_model_roster() -> None:
    raw = _load_curated_raw()
    actual = {
        (provider_id, endpoint_id): set(endpoint["models"])
        for provider_id, provider in raw["providers"].items()
        for endpoint_id, endpoint in provider["endpoints"].items()
    }

    assert actual == {
        ("anthropic", "anthropic-messages"): {
            "claude-fable-5-2",
            "claude-haiku-5-5",
            "claude-opus-5-5",
            "claude-sonnet-5-5",
        },
        ("baidu-qianfan", "openai-completions-cn"): {
            "ernie-5.1",
            "ernie-5.5-flash-preview",
            "ernie-light-dt-1.0",
        },
        ("dashscope", "openai-responses"): {
            "qwen3.7-plus",
            "qwen3.8-flash",
            "qwen3.8-max",
            "qwen4-max",
        },
        ("deepseek", "openai-completions"): {"deepseek-flash", "deepseek-v4-pro"},
        ("kimi-code", "kimi-code-openai"): {
            "k3.1-pro",
            "k3.1-pro-highspeed",
            "kimi-for-coding",
        },
        ("kimi-code", "kimi-code-anthropic"): {
            "k3.1-pro",
            "k3.1-pro-highspeed",
            "kimi-for-coding",
        },
        ("minimax", "anthropic-messages"): {"MiniMax-M3", "MiniMax-M3.1-Flash", "MiniMax-M4"},
        ("moonshot", "openai-completions"): {
            "kimi-k3.1-pro",
            "kimi-k3.1-pro-highspeed",
        },
        ("openai", "openai-responses"): {
            "gpt-6-luna",
            "gpt-6.1-terra",
            "gpt-6.2-astra",
            "gpt-6.2-sol",
            "gpt-6.3-astra",
        },
        ("openai", "coding-responses"): {
            "gpt-6-luna",
            "gpt-6.1-terra",
            "gpt-6.2-astra",
            "gpt-6.2-sol",
            "gpt-6.3-astra",
        },
        ("stepfun", "openai-completions"): {"step-3.7-flash", "step-5-preview"},
        ("tencent-hunyuan", "openai-responses"): {"hy4", "hy4-flash"},
        ("volcano-ark", "openai-completions-cn-beijing"): {
            "doubao-seed-2-1-lite-260915",
            "doubao-seed-2-1-pro-260915",
            "doubao-seed-evolving",
        },
        ("zai", "openai-completions"): {"glm-5.3", "glm-5.3-flash", "glm-5.3-flashx"},
    }


def test_curated_catalog_has_no_removed_model_contract_fields() -> None:
    raw = _load_curated_raw()
    removed_fields = {"compat", "protocol", "dialect"}

    for provider in raw["providers"].values():
        for endpoint in provider["endpoints"].values():
            assert removed_fields.isdisjoint(endpoint)
            for model in endpoint["models"].values():
                assert removed_fields.isdisjoint(model)


def test_curated_catalog_uses_core_adapter_configs() -> None:
    registry = _load_curated_registry()

    adapters = {
        (endpoint.provider_id, endpoint.id): type(endpoint.adapter)
        for endpoint in registry.list_endpoints()
    }

    assert adapters[("anthropic", "anthropic-messages")] is AnthropicMessagesConfig
    assert adapters[("openai", "openai-responses")] is OpenAIResponsesConfig
    assert adapters[("openai", "coding-responses")] is OpenAIResponsesConfig
    assert adapters[("deepseek", "openai-completions")] is OpenAICompletionsConfig
    assert adapters[("moonshot", "openai-completions")] is OpenAICompletionsConfig


def test_minimax_anthropic_catalog_uses_sdk_base_url_and_short_cache() -> None:
    registry = _load_curated_registry()
    endpoint = registry.get_endpoint("minimax", "anthropic-messages")

    assert endpoint is not None
    assert endpoint.base_url == "https://api.minimax.io/anthropic"
    assert isinstance(endpoint.adapter, AnthropicMessagesConfig)
    assert endpoint.adapter.long_cache_retention is False


def test_kimi_code_catalog_uses_its_own_api_key_not_moonshot_platform_key() -> None:
    registry = _load_curated_registry()
    provider = registry.get_provider("kimi-code")
    anthropic_endpoint = registry.get_endpoint("kimi-code", "kimi-code-anthropic")
    anthropic_model = registry.get_model(
        "kimi-code", "kimi-code-anthropic", "kimi-for-coding"
    )
    openai_endpoint = registry.get_endpoint("kimi-code", "kimi-code-openai")
    openai_model = registry.get_model(
        "kimi-code", "kimi-code-openai", "kimi-for-coding"
    )

    assert provider is not None
    assert anthropic_endpoint is not None
    assert openai_endpoint is not None
    for model in (anthropic_model, openai_model):
        assert model.auth is not None
        assert model.auth.kind == "apiKey"
        assert model.auth.api_key_env == "KIMI_CODE_API_KEY"
        assert model.auth.header == "Authorization"
        assert model.auth.prefix == "Bearer "
        assert model.pricing is None
        assert model.supports_temperature is False
        assert model.capabilities.input == ("text", "image")
    assert anthropic_endpoint.base_url == "https://api.kimi.com/coding"
    assert openai_endpoint.base_url == "https://api.kimi.com/coding/v1"
    assert anthropic_model.name == openai_model.name == "Kimi Code K2.8 Preview"


def test_kimi_code_openai_requests_usage_in_streaming_chunks() -> None:
    registry = _load_curated_registry()

    for model_id in ("kimi-for-coding", "k3.1-pro", "k3.1-pro-highspeed"):
        model = registry.get_model("kimi-code", "kimi-code-openai", model_id)
        assert isinstance(model.adapter, OpenAICompletionsConfig)
        assert model.adapter.streaming_usage is True


def test_kimi_k31_catalog_uses_distinct_api_ids_and_effort_defaults() -> None:
    registry = _load_curated_registry()

    for suffix in ("", "-highspeed"):
        moonshot = registry.get_model(
            "moonshot", "openai-completions", f"kimi-k3.1-pro{suffix}"
        )
        code_openai = registry.get_model(
            "kimi-code", "kimi-code-openai", f"k3.1-pro{suffix}"
        )
        code_anthropic = registry.get_model(
            "kimi-code", "kimi-code-anthropic", f"k3.1-pro{suffix}"
        )
        for model in (moonshot, code_openai, code_anthropic):
            assert model.capabilities.context_window == 1048576
            assert model.capabilities.reasoning_efforts == ("low", "high", "max")
            assert model.capabilities.reasoning is True
            assert model.capabilities.input == ("text", "image")
            assert model.capabilities.max_tokens is None

        assert moonshot.defaults["reasoningEffort"] == "max"
        assert moonshot.pricing is None
        assert isinstance(moonshot.adapter, OpenAICompletionsConfig)
        assert moonshot.adapter.reasoning_effort is True
        assert moonshot.adapter.reasoning_format == "openai"
        assert moonshot.adapter.assistant_reasoning_content is True

        assert code_openai.defaults["reasoningEffort"] == "high"
        assert code_anthropic.defaults["reasoningEffort"] == "high"
        assert code_openai.auth.api_key_env == "KIMI_CODE_API_KEY"
        assert code_anthropic.auth.api_key_env == "KIMI_CODE_API_KEY"
        assert isinstance(code_openai.adapter, OpenAICompletionsConfig)
        assert code_openai.adapter.reasoning_effort is True
        assert code_openai.adapter.reasoning_format == "openai"
        assert isinstance(code_anthropic.adapter, AnthropicMessagesConfig)
        assert code_anthropic.adapter.thinking_mode == "adaptive"


def test_curated_openai_style_custom_base_urls_declare_adapter() -> None:
    raw = _load_curated_raw()

    for provider_id, provider in raw["providers"].items():
        for endpoint_id, endpoint in provider["endpoints"].items():
            if provider_id == "openai" or endpoint["api"] != "openai-completions":
                continue
            if not (endpoint.get("baseUrl") or endpoint.get("baseUrlEnv")):
                continue
            assert endpoint.get("adapter"), (provider_id, endpoint_id)


def test_deepseek_flash_has_current_vision_and_effort_metadata() -> None:
    model = _load_curated_registry().get_model(
        "deepseek", "openai-completions", "deepseek-flash"
    )

    assert model.alias == "fast-chat"
    assert model.capabilities.context_window == 1048576
    assert model.capabilities.max_tokens == 393216
    assert model.capabilities.input == ("text", "image")
    assert model.capabilities.reasoning_efforts == ("low", "high", "max")
    assert model.pricing is not None
    assert (model.pricing.input, model.pricing.output, model.pricing.cache_read) == (
        0.3,
        1.2,
        0.006,
    )


def test_gpt_6_models_resolve_on_both_openai_responses_routes() -> None:
    registry = _load_curated_registry()
    expected_prices = {
        "gpt-6.2-astra": (8, 40, 0.4),
        "gpt-6.2-sol": (2, 10, 0.1),
        "gpt-6.1-terra": (1, 5, 0.05),
        "gpt-6-luna": (0.1, 0.5, 0.01),
    }

    for model_id, (input_price, output_price, cache_price) in expected_prices.items():
        api = registry.get_model("openai", "openai-responses", model_id)
        coding = registry.get_model("openai", "coding-responses", model_id)

        assert api.capabilities.context_window == 1050000
        assert api.capabilities.max_tokens == 128000
        assert api.defaults["reasoningEffort"] == "medium"
        assert api.supports_tool_use is True
        assert api.supports_temperature is False
        assert api.pricing is not None
        assert (api.pricing.input, api.pricing.output, api.pricing.cache_read) == (
            input_price,
            output_price,
            cache_price,
        )
        assert coding.capabilities.context_window == 1050000
        assert coding.pricing is None
        assert coding.adapter.max_output_tokens is False

    terra = registry.get_model("openai", "openai-responses", "gpt-6.1-terra")
    assert terra.knowledge == "2026-06-01"
    assert terra.capabilities.reasoning_efforts == (
        "none",
        "low",
        "medium",
        "high",
        "xhigh",
        "max",
    )


def test_gpt_6_3_astra_uses_route_specific_catalog_metadata() -> None:
    registry = _load_curated_registry()
    api = registry.get_model("openai", "openai-responses", "gpt-6.3-astra")
    coding = registry.get_model("openai", "coding-responses", "gpt-6.3-astra")

    for model in (api, coding):
        assert model.api == "openai-responses"
        assert model.upstream_id is None
        assert model.capabilities.max_tokens == 128000
        assert model.capabilities.input == ("text", "image")
        assert model.capabilities.reasoning_efforts == (
            "low",
            "medium",
            "high",
            "xhigh",
            "max",
        )
        assert model.capabilities.reasoning_required is True

    assert api.auth is not None and api.auth.kind == "apiKey"
    assert api.capabilities.context_window == 1050000
    assert api.defaults["reasoningEffort"] == "medium"
    assert api.provider_compaction == "openai-responses"
    assert api.pricing is not None
    assert (
        api.pricing.input,
        api.pricing.output,
        api.pricing.cache_read,
        api.pricing.cache_write,
    ) == (8, 40, 0.4, 10)

    assert coding.auth is not None and coding.auth.kind == "oauth"
    assert coding.capabilities.context_window == 272000
    assert coding.defaults["reasoningEffort"] == "low"
    assert coding.provider_compaction is None
    assert coding.pricing is None


def test_curated_catalog_keeps_corrected_base_pricing() -> None:
    registry = _load_curated_registry()
    expected = {
        ("baidu-qianfan", "openai-completions-cn", "ernie-5.1"): (
            "CNY",
            4,
            18,
            None,
        ),
        ("minimax", "anthropic-messages", "MiniMax-M4"): ("USD", 0.8, 3.1, 0.05),
        ("minimax", "anthropic-messages", "MiniMax-M3.1-Flash"): (
            "USD",
            0.15,
            0.6,
            0.015,
        ),
        ("zai", "openai-completions", "glm-5.3"): ("USD", 1.4, 4.4, 0.26),
        ("zai", "openai-completions", "glm-5.3-flash"): ("USD", 0.15, 0.5, 0.03),
        ("anthropic", "anthropic-messages", "claude-sonnet-5-5"): ("USD", 2, 10, 0.2),
    }

    for model_ref, pricing_values in expected.items():
        model = registry.get_model(*model_ref)
        assert model.pricing is not None
        assert (
            model.pricing.currency,
            model.pricing.input,
            model.pricing.output,
            model.pricing.cache_read,
        ) == pricing_values


def test_coding_route_is_oauth_openai_responses_without_product_adapter() -> None:
    registry = _load_curated_registry()
    provider = registry.get_provider("openai")
    endpoint = registry.get_endpoint("openai", "coding-responses")
    model = registry.get_model("openai", "coding-responses", "gpt-6.2-sol")

    assert provider is not None
    assert provider.auth is None
    assert endpoint is not None
    assert endpoint.api == "openai-responses"
    assert endpoint.base_url == "https://chatgpt.com/backend-api/codex"
    assert endpoint.preferred is False
    assert endpoint.auth is not None
    assert endpoint.auth.kind == "oauth"
    assert endpoint.auth.provider is None
    assert endpoint.auth.api_key_env is None
    assert endpoint.auth.api_key_envs == ()
    assert dict(endpoint.headers) == {
        "originator": "loushang",
        "OpenAI-Beta": "responses=experimental",
    }
    assert model.provider_id == "openai"
    assert model.upstream_id is None
    assert "codex" not in model.api


def test_openai_api_key_auth_is_scoped_to_the_public_api_endpoint() -> None:
    registry = _load_curated_registry()
    endpoint = registry.get_endpoint("openai", "openai-responses")
    model = registry.get_model("openai", "openai-responses", "gpt-6.2-sol")

    assert endpoint is not None
    assert endpoint.auth is not None
    assert endpoint.auth.kind == "apiKey"
    assert endpoint.auth.api_key_env == "OPENAI_API_KEY"
    assert model.auth is not None
    assert model.auth.api_key_env == "OPENAI_API_KEY"
