"""Private first-party Provider adapter for ``coding.lsp.default``.

This module is exact-version locked by the checked-in first-party Plugin.  It is
not a public Plugin SDK or an ambient service-locator boundary.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

from loushang.coding.composition.capabilities import CODING_LSP_CAPABILITY
from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.lsp.binding import _CodingLspQueries
from loushang.coding.lsp.diagnostics import DiagnosticInboxSnapshot
from loushang.coding.lsp.model import CodeDiagnostic, LspServerDefinition
from loushang.coding.lsp.ports import InspectSymbolRuntime as CodingLspToolRuntimePort
from loushang.coding.lsp.runtime import (
    CodingLspRuntime,
    CodingLspSessionAccess,
    _bind_coding_lsp_runtime_from_launcher,
)
from loushang.coding.lsp.status import LspSessionStatus
from loushang.harness.capabilities.contracts import (
    CapabilityContractRange,
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
from loushang.harness.capabilities.language_server_provider import (
    LanguageServerProviderConfigCodec,
    LanguageServerProviderOwner,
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
CODING_LSP_TOOL_RUNTIME_REQUIREMENT = CapabilityRequirement(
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
class CodingLspSessionCapabilityConsumer:
    """Exact-generation non-owning Product view of the semantic facet."""

    facets: CapabilityFacetSet

    def __post_init__(self) -> None:
        if self.facets.requirement != CODING_LSP_SESSION_REQUIREMENT:
            raise ValueError(
                "Coding LSP Session Consumer received the wrong facet view"
            )

    @property
    def access(self) -> CodingLspSessionAccess:
        value = self.facets.require(CODING_LSP_SEMANTIC_FACET)
        require_provider_facet_members(
            value, ("status", "stop"), label="Coding LSP Provider semantic facet"
        )
        return cast(CodingLspSessionAccess, value)


@dataclass(frozen=True, slots=True)
class CodingLspToolRuntimeCapabilityConsumer:
    """Exact-generation view limited to the LSP Tool-runtime facet."""

    facets: CapabilityFacetSet

    def __post_init__(self) -> None:
        if self.facets.requirement != CODING_LSP_TOOL_RUNTIME_REQUIREMENT:
            raise ValueError("Coding LSP Consumer received the wrong facet view")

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
class CodingLspPluginConfigV1:
    """Canonical Product-owned inputs retained by one Plugin reservation."""

    workspace_root: Path
    definitions: tuple[LspServerDefinition, ...]
    baseline_environment: Mapping[str, str]
    config_version: int = CODING_LSP_PLUGIN_CONFIG_VERSION

    def __post_init__(self) -> None:
        root, definitions, environment = _CONFIG_CODEC.normalize(
            self.workspace_root, self.definitions, self.baseline_environment, self.config_version,
        )
        object.__setattr__(self, "workspace_root", root)
        object.__setattr__(self, "definitions", definitions)
        object.__setattr__(self, "baseline_environment", environment)

    @classmethod
    def from_runtime_inputs(
        cls,
        *,
        workspace_root: str | Path,
        definitions: Iterable[LspServerDefinition],
        baseline_environment: Mapping[str, str],
    ) -> CodingLspPluginConfigV1:
        root = Path(workspace_root)
        return cls(
            workspace_root=root,
            definitions=tuple(definitions),
            baseline_environment=baseline_environment,
        )

    @classmethod
    def from_mapping(cls, value: object) -> CodingLspPluginConfigV1:
        return _CONFIG_CODEC.decode(value, construct=cls)

    def to_dict(self) -> dict[str, object]:
        return _CONFIG_CODEC.encode(
            self.workspace_root, self.definitions, self.baseline_environment, self.config_version,
        )


@dataclass(frozen=True, slots=True)
class _CodingLspSessionView:
    _owner: LanguageServerProviderOwner[CodingLspRuntime] = field(repr=False)

    def status(self) -> LspSessionStatus:
        return self._owner.runtime.status()

    async def stop(
        self,
        *,
        definition_id: str,
        workspace_root: str | Path,
    ) -> bool:
        return await self._owner.runtime.stop(
            definition_id=definition_id,
            workspace_root=workspace_root,
        )


@dataclass(frozen=True, slots=True)
class _CodingLspToolRuntimeView(_CodingLspQueries):
    _owner: LanguageServerProviderOwner[CodingLspRuntime] = field(repr=False)

    def _query_target(self) -> CodingLspRuntime:
        return self._owner.runtime


@dataclass(frozen=True, slots=True)
class _CodingLspDiagnosticsView:
    _owner: LanguageServerProviderOwner[CodingLspRuntime] = field(repr=False)

    def current(self) -> tuple[CodeDiagnostic, ...]:
        return self._owner.runtime.current_diagnostics()

    def snapshot(self) -> DiagnosticInboxSnapshot:
        return self._owner.runtime.diagnostics_snapshot()


_BUNDLE_VIEWS = (
    (CODING_LSP_SEMANTIC_FACET, _CodingLspSessionView),
    (CODING_LSP_TOOL_RUNTIME_FACET, _CodingLspToolRuntimeView),
    (CODING_LSP_DIAGNOSTICS_FACET, _CodingLspDiagnosticsView),
)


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
        make_runtime=_bind_coding_lsp_runtime_from_launcher,
        views=_BUNDLE_VIEWS,
    )


async def dispose_coding_lsp_provider(value: CapabilityBundleValue) -> None:
    """Dispose only the runtime returned by this complete-Bundle factory."""

    await dispose_language_server_provider_bundle(value, _BUNDLE_VIEWS, product_label="Coding")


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
