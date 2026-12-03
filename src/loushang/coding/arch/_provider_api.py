"""Private first-party Provider adapter for ``coding.arch.default``.

This exact-version Product seam is consumed only by the checked-in Plugin.  It
does not expose the future public Plugin author SDK.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from loushang.coding.arch.tool import (
    ImportGraphInspectionRuntime as CodingArchToolRuntimePort,
)
from loushang.coding.composition.capabilities import CODING_ARCH_CAPABILITY
from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.package.arch_private_cache import (
    write_coding_arch_private_windows_snapshot,
)
from loushang.harness.capabilities.contracts import (
    CapabilityContractRange,
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
from loushang.harness.capabilities.import_graph_provider import (
    ImportGraphProviderConfigCodec,
    bind_import_graph_provider_bundle,
    dispose_import_graph_provider_bundle,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleValue,
    CapabilityProviderContext,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.capabilities.workspace_contracts import (
    WORKSPACE_LIST_FACET,
    WORKSPACE_READ_FACET,
    WORKSPACE_SEARCH_FACET,
)
from loushang.harness.plugin_authoring.capability_provider import (
    PLUGIN_PROVIDER_SELECTION_RULE,
)
from loushang.harness.tools.workspace.import_graph.inspection import (
    WorkspaceImportGraphAnalysisView,
    WorkspaceImportGraphDiagnosticsView,
    WorkspaceImportGraphToolView,
)

CODING_ARCH_PLUGIN_CONFIG_VERSION = 1
CODING_ARCH_PRIVATE_STATE_SCHEMA_VERSION = 1
CODING_ARCH_DEFAULT_PRIVATE_STATE_QUOTA_BYTES = 64 * 1024 * 1024
CODING_ARCH_MAX_PRIVATE_STATE_QUOTA_BYTES = 1024 * 1024 * 1024

CODING_ARCH_ANALYSIS_FACET = "analysis"
CODING_ARCH_TOOL_RUNTIME_FACET = "tool-runtime"
CODING_ARCH_DIAGNOSTICS_FACET = "diagnostics"

CODING_ARCH_WORKSPACE_REQUIREMENT = CapabilityRequirement(
    capability="harness.workspace",
    facets=(WORKSPACE_READ_FACET, WORKSPACE_LIST_FACET, WORKSPACE_SEARCH_FACET),
    compatible_contract=CapabilityContractRange.exact(1),
)
CODING_ARCH_CAPABILITY_DEFINITION = CapabilityDefinition(
    capability_id=CODING_ARCH_CAPABILITY,
    owner_id="coding",
    contract_version=1,
    facets=(
        CODING_ARCH_ANALYSIS_FACET,
        CODING_ARCH_TOOL_RUNTIME_FACET,
        CODING_ARCH_DIAGNOSTICS_FACET,
    ),
    scope="session",
    refresh_boundary="sealed",
    phase="final",
    authority_ceiling=frozenset({"filesystem"}),
)
CODING_ARCH_TOOL_RUNTIME_REQUIREMENT = CapabilityRequirement(
    capability=CODING_ARCH_CAPABILITY,
    facets=(CODING_ARCH_TOOL_RUNTIME_FACET,),
    compatible_contract=CapabilityContractRange.exact(1),
)
CODING_ARCH_ANALYSIS_REQUIREMENT = CapabilityRequirement(
    capability=CODING_ARCH_CAPABILITY,
    facets=(CODING_ARCH_ANALYSIS_FACET, CODING_ARCH_DIAGNOSTICS_FACET),
    compatible_contract=CapabilityContractRange.exact(1),
)


class CodingArchPluginConfigError(ValueError):
    """Stable rejection for malformed private Provider binding inputs."""

    code = "invalid_coding_arch_plugin_configuration"


_CONFIG_CODEC = ImportGraphProviderConfigCodec(
    label="Coding Arch",
    version=CODING_ARCH_PLUGIN_CONFIG_VERSION,
    schema_version=CODING_ARCH_PRIVATE_STATE_SCHEMA_VERSION,
    max_quota_bytes=CODING_ARCH_MAX_PRIVATE_STATE_QUOTA_BYTES,
    error=CodingArchPluginConfigError,
)


@dataclass(frozen=True, slots=True)
class CodingArchPluginConfigV1:
    """Canonical Product-owned inputs retained by one Arch reservation."""

    workspace_root: Path
    private_data_root: Path
    private_state_quota_bytes: int = CODING_ARCH_DEFAULT_PRIVATE_STATE_QUOTA_BYTES
    private_state_schema_version: int = CODING_ARCH_PRIVATE_STATE_SCHEMA_VERSION
    config_version: int = CODING_ARCH_PLUGIN_CONFIG_VERSION

    def __post_init__(self) -> None:
        workspace_root, private_data_root = _CONFIG_CODEC.normalize(self)
        object.__setattr__(self, "workspace_root", workspace_root)
        object.__setattr__(self, "private_data_root", private_data_root)

    @classmethod
    def from_runtime_inputs(
        cls,
        *,
        workspace_root: str | Path,
        private_data_root: str | Path,
        private_state_quota_bytes: int = (
            CODING_ARCH_DEFAULT_PRIVATE_STATE_QUOTA_BYTES
        ),
    ) -> CodingArchPluginConfigV1:
        return cls(
            workspace_root=Path(workspace_root),
            private_data_root=Path(private_data_root),
            private_state_quota_bytes=private_state_quota_bytes,
        )

    @classmethod
    def from_mapping(cls, value: object) -> CodingArchPluginConfigV1:
        return _CONFIG_CODEC.decode(value, construct=cls)

    def to_dict(self) -> dict[str, object]:
        return _CONFIG_CODEC.encode(self)


@dataclass(frozen=True, slots=True)
class CodingArchToolRuntimeCapabilityConsumer:
    """Exact-generation view limited to the Arch Tool-runtime facet."""

    facets: CapabilityFacetSet

    def __post_init__(self) -> None:
        if self.facets.requirement != CODING_ARCH_TOOL_RUNTIME_REQUIREMENT:
            raise ValueError("Coding Arch Consumer received the wrong facet view")

    @property
    def runtime(self) -> CodingArchToolRuntimePort:
        return cast(
            CodingArchToolRuntimePort,
            self.facets.require(CODING_ARCH_TOOL_RUNTIME_FACET),
        )


@dataclass(frozen=True, slots=True)
class CodingArchAnalysisCapabilityConsumer:
    """Exact-generation view limited to analysis and diagnostics facets."""

    facets: CapabilityFacetSet

    def __post_init__(self) -> None:
        if self.facets.requirement != CODING_ARCH_ANALYSIS_REQUIREMENT:
            raise ValueError("Coding Arch Consumer received the wrong facet view")

    @property
    def analysis(self) -> object:
        return self.facets.require(CODING_ARCH_ANALYSIS_FACET)

    @property
    def diagnostics(self) -> object:
        return self.facets.require(CODING_ARCH_DIAGNOSTICS_FACET)


class _CodingArchAnalysisView(WorkspaceImportGraphAnalysisView):
    __slots__ = ()


class _CodingArchToolRuntimeView(WorkspaceImportGraphToolView):
    __slots__ = ()


class _CodingArchDiagnosticsView(WorkspaceImportGraphDiagnosticsView):
    __slots__ = ()


_BUNDLE_VIEWS = (
    (CODING_ARCH_ANALYSIS_FACET, _CodingArchAnalysisView),
    (CODING_ARCH_TOOL_RUNTIME_FACET, _CodingArchToolRuntimeView),
    (CODING_ARCH_DIAGNOSTICS_FACET, _CodingArchDiagnosticsView),
)


def coding_arch_capability_provider() -> CapabilityBundleProvider:
    """Describe the fixed private Provider without constructing live state."""

    return CapabilityBundleProvider.for_definition(
        CODING_ARCH_CAPABILITY_DEFINITION,
        provider_id="coding.arch.default",
        implementation_version=1,
        requirements=(CODING_ARCH_WORKSPACE_REQUIREMENT,),
        required_authorities=frozenset({"filesystem"}),
        source_id="plugin:coding.arch.default",
        selection_rule=PLUGIN_PROVIDER_SELECTION_RULE,
    )


def create_coding_arch_provider(
    context: CapabilityProviderContext,
) -> CapabilityBundleValue:
    """Construct one lazy Arch Bundle from exact Product inputs."""

    return bind_import_graph_provider_bundle(
        context,
        product_id=CODING_PRODUCT_ID,
        product_label="Coding",
        label="Coding Arch",
        workspace_requirement=CODING_ARCH_WORKSPACE_REQUIREMENT,
        read_config=CodingArchPluginConfigV1.from_mapping,
        private_writer=write_coding_arch_private_windows_snapshot,
        views=_BUNDLE_VIEWS,
    )


def dispose_coding_arch_provider(value: CapabilityBundleValue) -> None:
    """Dispose only the owner shared by the exact Arch Bundle facets."""

    dispose_import_graph_provider_bundle(value, _BUNDLE_VIEWS, label="Coding Arch")


__all__ = [
    "CODING_ARCH_ANALYSIS_FACET",
    "CODING_ARCH_ANALYSIS_REQUIREMENT",
    "CODING_ARCH_CAPABILITY_DEFINITION",
    "CODING_ARCH_DEFAULT_PRIVATE_STATE_QUOTA_BYTES",
    "CODING_ARCH_DIAGNOSTICS_FACET",
    "CODING_ARCH_MAX_PRIVATE_STATE_QUOTA_BYTES",
    "CODING_ARCH_PLUGIN_CONFIG_VERSION",
    "CODING_ARCH_PRIVATE_STATE_SCHEMA_VERSION",
    "CODING_ARCH_TOOL_RUNTIME_FACET",
    "CODING_ARCH_TOOL_RUNTIME_REQUIREMENT",
    "CODING_ARCH_WORKSPACE_REQUIREMENT",
    "CodingArchPluginConfigError",
    "CodingArchPluginConfigV1",
    "CodingArchAnalysisCapabilityConsumer",
    "CodingArchToolRuntimeCapabilityConsumer",
    "CodingArchToolRuntimePort",
    "coding_arch_capability_provider",
    "create_coding_arch_provider",
    "dispose_coding_arch_provider",
]
