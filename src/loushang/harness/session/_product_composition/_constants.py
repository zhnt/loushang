"""Shared Agent-host capability constants for Product composition assembly."""

from typing import Protocol, TypedDict, TypeVar

from loushang.harness.capabilities import (
    MODEL_INPUT_CAPABILITY_DEFINITION,
    WORKSPACE_CAPABILITY_DEFINITION,
)
from loushang.harness.plugin_management.records import PluginPackageRevisionRefV1
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.session.plugin_lifecycle._session_lease import (
    _RuntimeClaimingBaseLease,
)

_BaseChangeT = TypeVar("_BaseChangeT", covariant=True)

_AGENT_HOST_DEFINITIONS = (
    MODEL_INPUT_CAPABILITY_DEFINITION,
    WORKSPACE_CAPABILITY_DEFINITION,
)
_AGENT_HOST_REQUIRED_ROOTS = (MODEL_INPUT_CAPABILITY_DEFINITION.capability_id,)
_AGENT_HOST_CAPABILITY_IDS = tuple(
    definition.capability_id for definition in _AGENT_HOST_DEFINITIONS
)


class _BaseSessionLease(_RuntimeClaimingBaseLease, Protocol[_BaseChangeT]):
    def _bind_local_registrations(
        self,
        owners: tuple[tuple[str, tuple[str, ...]], ...],
    ) -> None: ...

    @property
    def package_revision(self) -> PluginPackageRevisionRefV1: ...

    @property
    def instance_revision_ref(self) -> PluginInstanceRevisionRef: ...

    def close(self) -> None: ...
    def evaluate_management_change(self) -> _BaseChangeT: ...


class _BasePluginStartupOptions(TypedDict):
    include_tool_contribution: bool
    include_tool_claim_prompt: bool
    include_skill_contribution: bool
    include_command_contribution: bool
