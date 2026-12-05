"""Exact Tool and Command owner adapters for the data-only ``coding.base``."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar, Protocol

from loushang.coding.resources.tool_pack import (
    _WINDOWS_BUILTIN_TOOL_PACK_ID,
    CODING_BUILTIN_TOOL_PACK,
)
from loushang.coding.resources.tool_pack import (
    create_coding_builtin_tool_definitions as create_coding_builtin_tool_definitions,
)
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAdmissionRecord,
)
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityOwnerAuthorityGate,
)
from loushang.harness.session.commands.catalog import STANDARD_SESSION_COMMANDS
from loushang.harness.session.tool_owner_binding import (
    DeferredToolRegistrationSlot,
    SessionToolRegistrationPort,
    _StandardCommandPackOwner,
    _WorkspaceToolPackOwner,
)
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.factory import ToolsOptions
from loushang.harness.tools.workspace.selection import windows_workspace_tool_name

_PLUGIN_ID = "coding.base"
_REGISTRATION_LABEL = "Coding base"
_TOOL_GENERATION = object()
_COMMAND_GENERATION = object()
_TOOL_OWNER_ID = "tools.workspace"
_TOOL_CATALOG_ID = "harness.workspace.core"
_COMMAND_CONTRIBUTION_ID = "coding.standard"
_COMMAND_OWNER_ID = "commands.session"
_COMMAND_CATALOG_ID = "harness.session.standard"
_TOOL_PACK_IDENTITIES = {
    CODING_BUILTIN_TOOL_PACK.name: tuple(sorted(CODING_BUILTIN_TOOL_PACK.tools)),
    _WINDOWS_BUILTIN_TOOL_PACK_ID: tuple(sorted(
        windows_workspace_tool_name(name) for name in CODING_BUILTIN_TOOL_PACK.tools
    )),
}
_COMMAND_NAMES = tuple(sorted(command.name for command in STANDARD_SESSION_COMMANDS))


class CodingBaseToolRegistrationPort(SessionToolRegistrationPort, Protocol):
    """Product-compatible name for the shared narrow registration port."""


@dataclass(slots=True)
class CodingBaseToolRegistrationSlot(DeferredToolRegistrationSlot):
    label: ClassVar[str] = "Coding base Tool"


class CodingBaseOwnerError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(slots=True)
class CodingBaseToolOwner(_WorkspaceToolPackOwner):
    _owner_id = _TOOL_OWNER_ID
    _plugin_id = _PLUGIN_ID
    _catalog_id = _TOOL_CATALOG_ID
    _label = _REGISTRATION_LABEL
    _generation_family = _TOOL_GENERATION
    _disposal_error = staticmethod(lambda: _generation_disposal_error("tool"))

    admission: OwnerContributionAdmissionRecord
    authority_gate: SessionCapabilityOwnerAuthorityGate = field(repr=False)
    options: ToolsOptions = field(default_factory=ToolsOptions, repr=False)
    scope_id: str = ""
    _bound: bool = field(default=False, init=False, repr=False)

    def _tool_identities(self) -> tuple[str, ...]:
        identities = _TOOL_PACK_IDENTITIES.get(self.admission.contribution_id)
        if identities is None:
            raise ValueError("Coding base Tool owner admission is not a reserved pack")
        return identities

    def _tool_definitions(self, options: ToolsOptions) -> list[ToolDefinition]:
        return create_coding_builtin_tool_definitions(options=options)


@dataclass(slots=True)
class CodingBaseCommandOwner(_StandardCommandPackOwner):
    _owner_id = _COMMAND_OWNER_ID
    _plugin_id = _PLUGIN_ID
    _contribution_id = _COMMAND_CONTRIBUTION_ID
    _catalog_id = _COMMAND_CATALOG_ID
    _command_names = _COMMAND_NAMES
    _label = _REGISTRATION_LABEL
    _generation_family = _COMMAND_GENERATION
    _disposal_error = staticmethod(lambda: _generation_disposal_error("command"))

    admission: OwnerContributionAdmissionRecord
    authority_gate: SessionCapabilityOwnerAuthorityGate = field(repr=False)
    scope_id: str
    _bound: bool = field(default=False, init=False, repr=False)

def _generation_disposal_error(kind: str) -> CodingBaseOwnerError:
    return CodingBaseOwnerError(
        f"Coding base {kind} generation disposal remains incomplete",
        code=f"coding_base_{kind}_generation_disposal_failed",
    )

__all__ = [
    "CodingBaseCommandOwner",
    "CodingBaseOwnerError",
    "CodingBaseToolOwner",
    "CodingBaseToolRegistrationPort",
    "CodingBaseToolRegistrationSlot",
]
