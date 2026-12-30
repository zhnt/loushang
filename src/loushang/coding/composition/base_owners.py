"""Exact Tool and Command owner adapters for the data-only ``coding.base``."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import ClassVar

from loushang.coding.resources.tool_pack import (
    _WINDOWS_BUILTIN_TOOL_PACK_ID,
    CODING_BUILTIN_TOOL_PACK,
    CODING_WORKSPACE_TOOL_PROFILE,
)
from loushang.harness.session.commands.catalog import STANDARD_SESSION_COMMANDS
from loushang.harness.session.tool_owner_binding import (
    DeferredToolRegistrationSlot,
    StandardCommandPackOwner,
    StandardCommandPackSpec,
    WorkspaceToolPackOwner,
    WorkspaceToolPackSpec,
)
from loushang.harness.tools.workspace.selection import workspace_tool_pack_identities

_PLUGIN_ID = "coding.base"
_REGISTRATION_LABEL = "Coding base"
_TOOL_GENERATION = object()
_COMMAND_GENERATION = object()
_TOOL_OWNER_ID = "tools.workspace"
_TOOL_CATALOG_ID = "harness.workspace.core"
_COMMAND_CONTRIBUTION_ID = "coding.standard"
_COMMAND_OWNER_ID = "commands.session"
_COMMAND_CATALOG_ID = "harness.session.standard"
_TOOL_PACK_IDENTITIES = workspace_tool_pack_identities(
    CODING_BUILTIN_TOOL_PACK, windows_pack_id=_WINDOWS_BUILTIN_TOOL_PACK_ID,
)
_COMMAND_NAMES = tuple(sorted(command.name for command in STANDARD_SESSION_COMMANDS))


@dataclass(slots=True)
class CodingBaseToolRegistrationSlot(DeferredToolRegistrationSlot):
    label: ClassVar[str] = "Coding base Tool"


class CodingBaseOwnerError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(slots=True)
class CodingBaseToolOwner(WorkspaceToolPackOwner):
    spec: ClassVar[WorkspaceToolPackSpec] = WorkspaceToolPackSpec(
        owner_id=_TOOL_OWNER_ID,
        plugin_id=_PLUGIN_ID,
        catalog_id=_TOOL_CATALOG_ID,
        label=_REGISTRATION_LABEL,
        generation_family=_TOOL_GENERATION,
        disposal_error=lambda: _generation_disposal_error("tool"),
        tool_packs=MappingProxyType(_TOOL_PACK_IDENTITIES),
        tool_profile=CODING_WORKSPACE_TOOL_PROFILE,
    )


@dataclass(slots=True)
class CodingBaseCommandOwner(StandardCommandPackOwner):
    spec: ClassVar[StandardCommandPackSpec] = StandardCommandPackSpec(
        owner_id=_COMMAND_OWNER_ID,
        plugin_id=_PLUGIN_ID,
        contribution_id=_COMMAND_CONTRIBUTION_ID,
        catalog_id=_COMMAND_CATALOG_ID,
        command_names=_COMMAND_NAMES,
        label=_REGISTRATION_LABEL,
        generation_family=_COMMAND_GENERATION,
        disposal_error=lambda: _generation_disposal_error("command"),
    )


def _generation_disposal_error(kind: str) -> CodingBaseOwnerError:
    return CodingBaseOwnerError(
        f"Coding base {kind} generation disposal remains incomplete",
        code=f"coding_base_{kind}_generation_disposal_failed",
    )

__all__ = [
    "CodingBaseCommandOwner",
    "CodingBaseOwnerError",
    "CodingBaseToolOwner",
    "CodingBaseToolRegistrationSlot",
]
