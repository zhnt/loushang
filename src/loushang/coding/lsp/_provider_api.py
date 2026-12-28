"""Private first-party Provider adapter for ``coding.lsp.default``.

This module is exact-version locked by the checked-in first-party Plugin.  It is
not a public Plugin SDK or an ambient service-locator boundary.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import cast

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.composition.capability_metadata import (
    CODING_LSP_CAPABILITY_DEFINITION,
    CODING_LSP_DIAGNOSTICS_FACET,
    CODING_LSP_SESSION_REQUIREMENT,
    CODING_LSP_TOOL_RUNTIME_FACET,
    CODING_LSP_TOOL_RUNTIME_REQUIREMENT,
    CODING_LSP_WORKSPACE_REQUIREMENT,
)
from loushang.harness.capabilities.graph_runtime import ExactCapabilityConsumerView
from loushang.harness.capabilities.language_server_provider import (
    LANGUAGE_SERVER_SEMANTIC_FACET as CODING_LSP_SEMANTIC_FACET,
)
from loushang.harness.capabilities.language_server_provider import (
    LanguageServerProviderConfig,
    LanguageServerProviderConfigCodec,
    LanguageServerSemanticConsumer,
    bind_language_server_provider_bundle,
    dispose_language_server_provider_bundle,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.plugin_authoring.capability_provider import (
    describe_plugin_capability_provider,
)
from loushang.harness.workspace.process.lsp_contracts import (
    InspectSymbolRuntime as CodingLspToolRuntimePort,
)
from loushang.harness.workspace.process.lsp_contracts import (
    LspServerDefinition,
)

CODING_LSP_PLUGIN_CONFIG_VERSION = 1


@dataclass(frozen=True, slots=True)
class CodingLspSessionCapabilityConsumer(LanguageServerSemanticConsumer):
    """Exact-generation non-owning Product view of the semantic facet."""

    _consumer_requirement = CODING_LSP_SESSION_REQUIREMENT
    _consumer_label = "Coding LSP Session"
    _semantic_facet_label = "Coding LSP Provider semantic facet"


@dataclass(frozen=True, slots=True)
class CodingLspToolRuntimeCapabilityConsumer(ExactCapabilityConsumerView):
    """Exact-generation view limited to the LSP Tool-runtime facet."""

    _consumer_requirement = CODING_LSP_TOOL_RUNTIME_REQUIREMENT
    _consumer_label = "Coding LSP"

    @property
    def runtime(self) -> CodingLspToolRuntimePort:
        return cast(
            CodingLspToolRuntimePort,
            self.facets.require(CODING_LSP_TOOL_RUNTIME_FACET),
        )


class CodingLspPluginConfigError(ValueError):
    """Stable rejection for malformed private Provider binding inputs."""

    code = "invalid_coding_lsp_plugin_configuration"


_CONFIG_CODEC = LanguageServerProviderConfigCodec(
    label="Coding LSP Plugin",
    version=CODING_LSP_PLUGIN_CONFIG_VERSION,
    definition_type=LspServerDefinition,
    error=CodingLspPluginConfigError,
    max_servers=64,
)


@dataclass(frozen=True, slots=True)
class CodingLspPluginConfigV1(LanguageServerProviderConfig[LspServerDefinition]):
    """Canonical Product-owned inputs retained by one Plugin reservation."""

    workspace_root: Path
    definitions: tuple[LspServerDefinition, ...]
    baseline_environment: Mapping[str, str]
    config_version: int = CODING_LSP_PLUGIN_CONFIG_VERSION

    _codec = _CONFIG_CODEC


coding_lsp_capability_provider: Callable[[], CapabilityBundleProvider] = partial(
    describe_plugin_capability_provider,
    CODING_LSP_CAPABILITY_DEFINITION,
    plugin_id="coding.lsp.default",
    requirements=(CODING_LSP_WORKSPACE_REQUIREMENT,),
    required_authorities=frozenset({"filesystem", "process"}),
)


create_coding_lsp_provider = partial(
    bind_language_server_provider_bundle,
    product_id=CODING_PRODUCT_ID,
    product_label="Coding",
    workspace_requirement=CODING_LSP_WORKSPACE_REQUIREMENT,
    read_config=CodingLspPluginConfigV1.from_mapping,
)

dispose_coding_lsp_provider = partial(
    dispose_language_server_provider_bundle, product_id=CODING_PRODUCT_ID, product_label="Coding",
)


__all__ = [
    "CODING_LSP_CAPABILITY_DEFINITION",
    "CODING_LSP_DIAGNOSTICS_FACET",
    "CODING_LSP_PLUGIN_CONFIG_VERSION",
    "CODING_LSP_SEMANTIC_FACET",
    "CODING_LSP_SESSION_REQUIREMENT",
    "CODING_LSP_TOOL_RUNTIME_FACET",
    "CODING_LSP_TOOL_RUNTIME_REQUIREMENT",
    "CODING_LSP_WORKSPACE_REQUIREMENT",
    "CodingLspPluginConfigError",
    "CodingLspPluginConfigV1",
    "CodingLspSessionCapabilityConsumer",
    "CodingLspToolRuntimeCapabilityConsumer",
    "CodingLspToolRuntimePort",
    "coding_lsp_capability_provider",
    "create_coding_lsp_provider",
    "dispose_coding_lsp_provider",
]
