"""Private exact-owner adapter for the ``coding.lsp.default`` Tool pack."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from loushang.coding.lsp._provider_api import (
    CODING_LSP_TOOL_RUNTIME_FACET,
    CODING_LSP_TOOL_RUNTIME_REQUIREMENT,
)
from loushang.coding.lsp.tools import (
    DOCUMENT_OUTLINE_TOOL_NAME,
    INSPECT_SYMBOL_TOOL_NAME,
    InspectSymbolRuntime,
    create_document_outline_tool_definition,
    create_inspect_symbol_tool_definition,
)
from loushang.harness.session.tool_owner_binding import (
    DeferredToolRegistrationSlot,
    ReservedToolPackDisposalError,
    _ReservedToolPackOwner,
)

_TOOL_NAMES = (DOCUMENT_OUTLINE_TOOL_NAME, INSPECT_SYMBOL_TOOL_NAME)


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
    _tool_names = _TOOL_NAMES
    _requirement = CODING_LSP_TOOL_RUNTIME_REQUIREMENT
    _label = "Coding LSP Tool"
    _tool_runtime_facet = CODING_LSP_TOOL_RUNTIME_FACET
    _disposal_error_type = CodingLspToolOwnerError
    _disposal_error_code = "coding_lsp_tool_generation_disposal_failed"

    _definition_factories = (
        create_document_outline_tool_definition,
        create_inspect_symbol_tool_definition,
    )


__all__ = [
    "CodingLspToolOwner",
    "CodingLspToolOwnerError",
    "CodingLspToolRegistrationSlot",
]
