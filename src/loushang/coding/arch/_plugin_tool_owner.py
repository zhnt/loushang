"""Private exact-owner adapter for the ``coding.arch.default`` Tool pack."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from loushang.coding.arch._provider_api import (
    CODING_ARCH_TOOL_RUNTIME_FACET,
    CODING_ARCH_TOOL_RUNTIME_REQUIREMENT,
    CodingArchToolRuntimePort,
)
from loushang.harness.session.tool_owner_binding import (
    DeferredToolRegistrationSlot,
    ReservedToolPackDisposalError,
    ReservedToolPackOwner,
    ReservedToolPackSpec,
)
from loushang.harness.tools.core import ToolDefinition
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
class CodingArchToolOwner(ReservedToolPackOwner[CodingArchToolRuntimePort]):
    """Bind one admitted Arch Tool pack to a future Session registration port."""

    spec = ReservedToolPackSpec(
        owner_id="coding.tools",
        plugin_id="coding.arch.default",
        contribution_id="coding-arch-tools",
        catalog_id="coding.arch.tools",
        tool_names=_TOOL_NAMES,
        requirement=CODING_ARCH_TOOL_RUNTIME_REQUIREMENT,
        label="Coding Arch Tool",
        tool_runtime_facet=CODING_ARCH_TOOL_RUNTIME_FACET,
        disposal_error_type=CodingArchToolOwnerError,
        disposal_error_code="coding_arch_tool_generation_disposal_failed",
    )

    @classmethod
    def definitions_for_runtime(cls, runtime: CodingArchToolRuntimePort) -> tuple[ToolDefinition, ...]:
        return (build_import_graph_inspection_tool(runtime, workspace_label="coding workspace"),)


__all__ = [
    "CodingArchToolOwner",
    "CodingArchToolOwnerError",
    "CodingArchToolRegistrationSlot",
]
