"""Inert Coding capability declarations for selection and tool reservation."""

from loushang.coding import _CODING_ARCH_CAPABILITY as CODING_ARCH_CAPABILITY
from loushang.coding import _CODING_LSP_CAPABILITY as CODING_LSP_CAPABILITY
from loushang.harness.capabilities.contracts import (
    CapabilityContractRange,
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.workspace_contracts import (
    LANGUAGE_SERVER_SEMANTIC_FACET as CODING_LSP_SEMANTIC_FACET,
)
from loushang.harness.capabilities.workspace_contracts import (
    WORKSPACE_LIST_FACET,
    WORKSPACE_PROCESS_LAUNCH_FACET,
    WORKSPACE_READ_FACET,
    WORKSPACE_SEARCH_FACET,
)
from loushang.harness.workspace.semantic_names import (
    DOCUMENT_OUTLINE_TOOL_NAME,
    INSPECT_IMPORT_GRAPH_TOOL_NAME,
    INSPECT_SYMBOL_TOOL_NAME,
)

CODING_LSP_EXACT_OWNER_TOOL_NAMES: tuple[str, ...] = (DOCUMENT_OUTLINE_TOOL_NAME, INSPECT_SYMBOL_TOOL_NAME)
CODING_ARCH_EXACT_OWNER_TOOL_NAMES: tuple[str, ...] = (INSPECT_IMPORT_GRAPH_TOOL_NAME,)
_SESSION_COMMAND_NAME = "lsp"
_SESSION_DISABLED_MESSAGE = "Coding LSP is disabled for this session."

CODING_ARCH_ANALYSIS_FACET = "analysis"
CODING_ARCH_TOOL_RUNTIME_FACET = "tool-runtime"
CODING_ARCH_DIAGNOSTICS_FACET = "diagnostics"

CODING_ARCH_WORKSPACE_REQUIREMENT = CapabilityRequirement(
    capability="harness.workspace",
    facets=(WORKSPACE_READ_FACET, WORKSPACE_LIST_FACET, WORKSPACE_SEARCH_FACET),
    compatible_contract=CapabilityContractRange.exact(1),
)
CODING_ARCH_CAPABILITY_DEFINITION: CapabilityDefinition = CapabilityDefinition(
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
CODING_ARCH_TOOL_RUNTIME_REQUIREMENT: CapabilityRequirement = CapabilityRequirement(
    capability=CODING_ARCH_CAPABILITY,
    facets=(CODING_ARCH_TOOL_RUNTIME_FACET,),
    compatible_contract=CapabilityContractRange.exact(1),
)
CODING_ARCH_ANALYSIS_REQUIREMENT = CapabilityRequirement(
    capability=CODING_ARCH_CAPABILITY,
    facets=(CODING_ARCH_ANALYSIS_FACET, CODING_ARCH_DIAGNOSTICS_FACET),
    compatible_contract=CapabilityContractRange.exact(1),
)


CODING_LSP_TOOL_RUNTIME_FACET = "tool-runtime"
CODING_LSP_DIAGNOSTICS_FACET = "diagnostics"

CODING_LSP_WORKSPACE_REQUIREMENT = CapabilityRequirement(
    capability="harness.workspace",
    facets=(WORKSPACE_READ_FACET, WORKSPACE_PROCESS_LAUNCH_FACET),
    compatible_contract=CapabilityContractRange.exact(1),
)

CODING_LSP_CAPABILITY_DEFINITION: CapabilityDefinition = CapabilityDefinition(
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
