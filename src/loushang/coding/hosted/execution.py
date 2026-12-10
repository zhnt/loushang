"""Explicitly selected Coding execution port; default Hosted composition is unchanged."""

from __future__ import annotations

from functools import partial

from loushang.apphost.integrations._foreground_application import (
    _bind_hosted_execution_profile,
    _execution_port_selector,
)
from loushang.apphost.integrations._session_commands import HostedLanguageServerCommands
from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1,
    CodingHostedSnapshotProjectionV1,
)
from loushang.apphost.integrations.session_control import (
    CodingHostedSessionBindingV1,
    CodingHostedSessionV1,
    _ExecutionSessionServiceAdapter,
    _ForegroundExecutionPublication,
    _HostedInteractiveGoalExecution,
)
from loushang.appservice.execution_registry import ExecutionLimitsV1
from loushang.appservice.execution_service import (
    HostedExecutionServiceBindingV1,
)
from loushang.coding.lsp.commands import _LSP_DISABLED_MESSAGE, LSP_SESSION_COMMAND_NAME

from .resume import CodingDeferredHostedSessionV1
from .session import CodingRealHostedSessionV1
from .session_goal import HostedSessionGoal


class CodingHostedExecutionSessionV1(
    _ExecutionSessionServiceAdapter[
        CodingHostedSnapshotProjectionV1,
        CodingHostedEventProjectionV1,
        CodingRealHostedSessionV1 | CodingDeferredHostedSessionV1,
    ],
    CodingHostedSessionV1,
    _HostedInteractiveGoalExecution,
):
    """Own the optional capability and the legacy surface on one real binding.

    The caller transfers exclusive binding ownership. No second Hosted adapter
    or direct input driver may run against that same AgentSession concurrently.
    """

    _detached_goal_type = CodingDeferredHostedSessionV1
    _session_commands_factory = staticmethod(partial(
        HostedLanguageServerCommands,
        command=LSP_SESSION_COMMAND_NAME, disabled_message=_LSP_DISABLED_MESSAGE,
    ))
    _goal_construction_error = staticmethod(HostedSessionGoal._goal_construction_error)

    _execution_live_type = CodingRealHostedSessionV1

    def __init__(
        self,
        binding: CodingRealHostedSessionV1 | CodingDeferredHostedSessionV1,
        *,
        owner: CodingHostedSessionBindingV1 | None = None,
    ) -> None:
        super().__init__(binding, owner=owner)

    def _allows_interactive_goal(self) -> bool:
        return type(self) is CodingHostedExecutionSessionV1


_select_coding_execution_port = _execution_port_selector(CodingHostedExecutionSessionV1)


def create_coding_execution_service_binding(
    application_id: str, *, service_instance_id: str | None = None,
    limits: ExecutionLimitsV1 = ExecutionLimitsV1(),
) -> HostedExecutionServiceBindingV1:
    """Explicit composition selection; create a fresh value per application instance."""
    return _bind_hosted_execution_profile(
        application_id, _select_coding_execution_port,
        service_instance_id=service_instance_id, limits=limits,
    )


_EXECUTION_PUBLICATION: _ForegroundExecutionPublication[
    CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1,
] = _ForegroundExecutionPublication(
    execution_types=(CodingRealHostedSessionV1, CodingDeferredHostedSessionV1),
    publish_execution=CodingHostedExecutionSessionV1,
    select_execution=_select_coding_execution_port,
)


__all__ = ["CodingHostedExecutionSessionV1"]
