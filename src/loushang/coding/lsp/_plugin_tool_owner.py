"""Private exact-owner adapter for the ``coding.lsp.default`` Tool pack."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from loushang.coding.lsp._provider_api import (
    CODING_LSP_TOOL_RUNTIME_FACET,
    CODING_LSP_TOOL_RUNTIME_REQUIREMENT,
    CodingLspToolRuntimeCapabilityConsumer,
)
from loushang.coding.lsp.tools import InspectSymbolRuntime
from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
from loushang.harness.coding.lsp import semantic_tool_pack
from loushang.harness.session.tool_owner_binding import (
    DeferredToolRegistrationSlot,
    ReservedToolPackDisposalError,
    _ReservedToolPackOwner,
)
from loushang.harness.tools.core import ToolDefinition

_PACK = semantic_tool_pack(workspace_label="Coding workspace")


@dataclass(slots=True)
class CodingLspToolRegistrationSlot(DeferredToolRegistrationSlot):
    label: ClassVar[str] = "Coding LSP Tool"


class CodingLspToolOwnerError(ReservedToolPackDisposalError):
    """Stable Product error for one exact LSP Tool owner generation."""

@dataclass(slots=True)
class CodingLspToolOwner(_ReservedToolPackOwner[InspectSymbolRuntime]):
    """Bind one admitted Tool pack to one future live Session registration port."""

    _owner_id = "coding.tools"
    _plugin_id = "coding.lsp.default"
    _contribution_id = "coding-lsp-tools"
    _catalog_id = "coding.lsp.tools"
    _tool_names = _PACK.names
    _requirement = CODING_LSP_TOOL_RUNTIME_REQUIREMENT
    _label = "Coding LSP Tool"
    _tool_runtime_facet = CODING_LSP_TOOL_RUNTIME_FACET
    _disposal_error_type = CodingLspToolOwnerError
    _disposal_error_code = "coding_lsp_tool_generation_disposal_failed"

    @classmethod
    def _definitions_for_runtime(cls, runtime: InspectSymbolRuntime) -> tuple[ToolDefinition, ...]:
        return _PACK.definitions(runtime)

    def _definitions_for_capture(self, facets: CapabilityFacetSet) -> tuple[ToolDefinition, ...]:
        consumer = CodingLspToolRuntimeCapabilityConsumer(facets)
        facets.require(self._tool_runtime_facet)
        return _PACK.bind(lambda: consumer.runtime)


__all__ = [
    "CodingLspToolOwner",
    "CodingLspToolOwnerError",
    "CodingLspToolRegistrationSlot",
]
