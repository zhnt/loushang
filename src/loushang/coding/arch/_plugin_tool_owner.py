"""Private exact-owner adapter for the ``coding.arch.default`` Tool pack."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import ClassVar

from loushang.coding.arch._provider_api import (
    CODING_ARCH_TOOL_RUNTIME_FACET,
    CODING_ARCH_TOOL_RUNTIME_REQUIREMENT,
    CodingArchToolRuntimePort,
)
from loushang.harness.session.tool_owner_binding import (
    DeferredToolRegistrationSlot,
    ReservedToolPackDisposalError,
    _ReservedToolPackOwner,
)
from loushang.harness.tools.workspace.import_graph.inspection import (
    INSPECT_IMPORT_GRAPH_TOOL_NAME,
    build_import_graph_inspection_tool,
)

_TOOL_NAMES = (INSPECT_IMPORT_GRAPH_TOOL_NAME,)


@dataclass(slots=True)
class CodingArchToolRegistrationSlot(DeferredToolRegistrationSlot):
    label: ClassVar[str] = "Coding Arch Tool"


class CodingArchToolOwnerError(ReservedToolPackDisposalError):
    """Stable Product error for one exact Arch Tool owner generation."""

@dataclass(slots=True)
class CodingArchToolOwner(_ReservedToolPackOwner[CodingArchToolRuntimePort]):
    """Bind one admitted Arch Tool pack to a future Session registration port."""

    _owner_id = "coding.tools"
    _plugin_id = "coding.arch.default"
    _contribution_id = "coding-arch-tools"
    _catalog_id = "coding.arch.tools"
    _tool_names = _TOOL_NAMES
    _requirement = CODING_ARCH_TOOL_RUNTIME_REQUIREMENT
    _label = "Coding Arch Tool"
    _tool_runtime_facet = CODING_ARCH_TOOL_RUNTIME_FACET
    _disposal_error_type = CodingArchToolOwnerError
    _disposal_error_code = "coding_arch_tool_generation_disposal_failed"

    _definition_factories = (partial(build_import_graph_inspection_tool, workspace_label="coding workspace"),)


__all__ = [
    "CodingArchToolOwner",
    "CodingArchToolOwnerError",
    "CodingArchToolRegistrationSlot",
]
