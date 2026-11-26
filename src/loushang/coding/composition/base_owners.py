"""Exact Tool and Command owner adapters for the data-only ``coding.base``."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import partial
from typing import ClassVar, Protocol

from loushang.coding.resources.tool_pack import (
    create_coding_builtin_tool_definitions as create_coding_builtin_tool_definitions,
)
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAdmissionRecord,
)
from loushang.harness.session.capability_composition_inputs import (
    RegistrationScopeGeneration,
    SessionCapabilityConsumerCapture,
    SessionCapabilityOwnerAuthorityGate,
    SessionCapabilityOwnerGenerationBinding,
    bind_owner_registration_scope,
)
from loushang.harness.session.command_controller import (
    SessionCommandGenerationRegistry,
)
from loushang.harness.session.tool_owner_binding import (
    DeferredToolRegistrationSlot,
    SessionToolRegistrationPort,
    _WorkspaceToolPackOwner,
    require_owner_scope,
    require_reserved_owner_admission,
)
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.factory import ToolsOptions

_PLUGIN_ID = "coding.base"
_REGISTRATION_LABEL = "Coding base"
_COMMAND_LABEL = f"{_REGISTRATION_LABEL} Command"
_TOOL_GENERATION = object()
_COMMAND_GENERATION = object()
_INACTIVE_RETIREMENT_MESSAGE = (
    "Coding base retirement evidence requires a live generation"
)
_TOOL_OWNER_ID = "tools.workspace"
_TOOL_CATALOG_ID = "harness.workspace.core"
_COMMAND_CONTRIBUTION_ID = "coding.standard"
_COMMAND_OWNER_ID = "commands.session"
_COMMAND_CATALOG_ID = "harness.session.standard"
_TOOL_PACK_IDENTITIES = {
    "coding.builtin": ("bash", "edit", "find", "grep", "ls", "read", "write"),
    "coding.builtin.windows": (
        "edit",
        "find",
        "grep",
        "ls",
        "read",
        "shell",
        "write",
    ),
}
_COMMAND_NAMES = (
    "branch",
    "changelog",
    "clone",
    "compact",
    "copy",
    "delete",
    "export",
    "extensions",
    "fork",
    "import",
    "new",
    "reload",
    "rename",
    "resume",
    "session",
    "tools",
    "tree",
)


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
class CodingBaseCommandOwner:
    admission: OwnerContributionAdmissionRecord
    authority_gate: SessionCapabilityOwnerAuthorityGate = field(repr=False)
    scope_id: str
    _bound: bool = field(default=False, init=False, repr=False)

    def __post_init__(self) -> None:
        require_reserved_owner_admission(
            self.admission,
            owner_id=_COMMAND_OWNER_ID,
            plugin_id=_PLUGIN_ID,
            kind="command_pack",
            contribution_id=_COMMAND_CONTRIBUTION_ID,
            collection_id=_COMMAND_CATALOG_ID,
            identities=_COMMAND_NAMES,
            requirements=(),
            label=_REGISTRATION_LABEL,
        )
        _validate_owner_common(self.admission, self.authority_gate, self.scope_id)

    def bind(
        self,
        registry: SessionCommandGenerationRegistry,
    ) -> SessionCapabilityOwnerGenerationBinding:
        if self._bound:
            raise RuntimeError("Coding base Command owner was already bound")
        if not isinstance(registry, SessionCommandGenerationRegistry):
            raise TypeError("Coding base Command registration port is invalid")
        self._bound = True
        return bind_owner_registration_scope(
            self.admission,
            self.authority_gate,
            stage=partial(self._stage, registry=registry),
            generation_family=_COMMAND_GENERATION,
            label=_REGISTRATION_LABEL,
            disposal_label=_COMMAND_LABEL,
            disposal_error=partial(_generation_disposal_error, "command"),
            inactive_retirement_message=_INACTIVE_RETIREMENT_MESSAGE,
        )

    def _stage(
        self,
        captures: tuple[SessionCapabilityConsumerCapture, ...],
        *,
        registry: SessionCommandGenerationRegistry,
    ) -> RegistrationScopeGeneration:
        if captures:
            raise ValueError(f"{_COMMAND_LABEL} owner declares no Consumers")
        scope = registry.stage_standard_pack_scope(
            self.admission,
            scope_id=self.scope_id,
            pack_id=_COMMAND_CATALOG_ID,
            expected_names=_COMMAND_NAMES,
            label=_COMMAND_LABEL,
        )
        return RegistrationScopeGeneration(scope, _COMMAND_GENERATION)


def _generation_disposal_error(kind: str) -> CodingBaseOwnerError:
    return CodingBaseOwnerError(
        f"Coding base {kind} generation disposal remains incomplete",
        code=f"coding_base_{kind}_generation_disposal_failed",
    )


def _validate_owner_common(
    admission: OwnerContributionAdmissionRecord,
    authority_gate: SessionCapabilityOwnerAuthorityGate,
    scope_id: str,
) -> None:
    if not isinstance(authority_gate, SessionCapabilityOwnerAuthorityGate):
        raise TypeError("Coding base owner requires an authority gate")
    require_owner_scope(admission, scope_id, label=_REGISTRATION_LABEL)


__all__ = [
    "CodingBaseCommandOwner",
    "CodingBaseOwnerError",
    "CodingBaseToolOwner",
    "CodingBaseToolRegistrationPort",
    "CodingBaseToolRegistrationSlot",
]
