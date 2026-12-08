"""Private first-party Provider adapter for ``coding.lsp.default``.

This module is exact-version locked by the checked-in first-party Plugin.  It is
not a public Plugin SDK or an ambient service-locator boundary.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from loushang.coding import _CODING_LSP_CAPABILITY as CODING_LSP_CAPABILITY
from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.harness.capabilities.contracts import (
    CapabilityContractRange,
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.graph_runtime import ExactCapabilityConsumerView
from loushang.harness.capabilities.language_server_provider import (
    LanguageServerProviderConfig,
    LanguageServerProviderConfigCodec,
    bind_language_server_provider_bundle,
    dispose_language_server_provider_bundle,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleValue,
    CapabilityProviderContext,
    require_provider_facet_members,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.capabilities.workspace_contracts import (
    WORKSPACE_PROCESS_LAUNCH_FACET,
    WORKSPACE_READ_FACET,
)
from loushang.harness.plugin_authoring.capability_provider import (
    PLUGIN_PROVIDER_SELECTION_RULE,
)
from loushang.harness.workspace.process._lsp_model import (
    LspServerDefinition,
)
from loushang.harness.workspace.process._lsp_ports import (
    InspectSymbolRuntime as CodingLspToolRuntimePort,
)
from loushang.harness.workspace.process._lsp_runtime import (
    CodingLspSessionAccess,
)

CODING_LSP_PLUGIN_CONFIG_VERSION = 1
CODING_LSP_SEMANTIC_FACET = "semantic"
CODING_LSP_TOOL_RUNTIME_FACET = "tool-runtime"
CODING_LSP_DIAGNOSTICS_FACET = "diagnostics"

CODING_LSP_WORKSPACE_REQUIREMENT = CapabilityRequirement(
    capability="harness.workspace",
    facets=(WORKSPACE_READ_FACET, WORKSPACE_PROCESS_LAUNCH_FACET),
    compatible_contract=CapabilityContractRange.exact(1),
)

CODING_LSP_CAPABILITY_DEFINITION = CapabilityDefinition(
    capability_id=CODING_LSP_CAPABILITY,
    owner_id="coding",
    contract_version=1,
    facets=(
        CODING_LSP_SEMANTIC_FACET,
        CODING_LSP_TOOL_RUNTIME_FACET,
        CODING_LSP_DIAGNOSTICS_FACET,
    ),
    scope="session",
    refresh_boundary="sealed",
    phase="final",
    authority_ceiling=frozenset({"filesystem", "process"}),
)
CODING_LSP_TOOL_RUNTIME_REQUIREMENT: CapabilityRequirement = CapabilityRequirement(
    capability=CODING_LSP_CAPABILITY_DEFINITION.capability_id,
    facets=(CODING_LSP_TOOL_RUNTIME_FACET,),
    compatible_contract=CapabilityContractRange.exact(
        CODING_LSP_CAPABILITY_DEFINITION.contract_version
    ),
)
CODING_LSP_SESSION_REQUIREMENT = CapabilityRequirement(
    capability=CODING_LSP_CAPABILITY_DEFINITION.capability_id,
    facets=(CODING_LSP_SEMANTIC_FACET,),
    compatible_contract=CapabilityContractRange.exact(
        CODING_LSP_CAPABILITY_DEFINITION.contract_version
    ),
)


@dataclass(frozen=True, slots=True)
class CodingLspSessionCapabilityConsumer(ExactCapabilityConsumerView):
    """Exact-generation non-owning Product view of the semantic facet."""

    _consumer_requirement = CODING_LSP_SESSION_REQUIREMENT
    _consumer_label = "Coding LSP Session"

    @property
    def access(self) -> CodingLspSessionAccess:
        value = self.facets.require(CODING_LSP_SEMANTIC_FACET)
        require_provider_facet_members(
            value, ("status", "stop"), label="Coding LSP Provider semantic facet"
        )
        return cast(CodingLspSessionAccess, value)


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


def coding_lsp_capability_provider() -> CapabilityBundleProvider:
    """Describe the fixed private Provider without constructing live state."""

    return CapabilityBundleProvider.for_definition(
        CODING_LSP_CAPABILITY_DEFINITION,
        provider_id="coding.lsp.default",
        implementation_version=1,
        requirements=(CODING_LSP_WORKSPACE_REQUIREMENT,),
        required_authorities=frozenset({"filesystem", "process"}),
        source_id="plugin:coding.lsp.default",
        selection_rule=PLUGIN_PROVIDER_SELECTION_RULE,
    )


def create_coding_lsp_provider(
    context: CapabilityProviderContext,
) -> CapabilityBundleValue:
    """Construct one lazy complete Bundle from declared dependency facets."""

    return bind_language_server_provider_bundle(
        context,
        product_id=CODING_PRODUCT_ID,
        product_label="Coding",
        workspace_requirement=CODING_LSP_WORKSPACE_REQUIREMENT,
        read_config=CodingLspPluginConfigV1.from_mapping,
    )


async def dispose_coding_lsp_provider(value: CapabilityBundleValue) -> None:
    """Dispose only the runtime returned by this complete-Bundle factory."""

    await dispose_language_server_provider_bundle(value, product_id=CODING_PRODUCT_ID, product_label="Coding")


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
