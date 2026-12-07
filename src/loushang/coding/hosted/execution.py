"""Explicitly selected Coding execution port; default Hosted composition is unchanged."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.apphost.integrations._foreground_application import (
    _bind_hosted_execution_profile,
    _execution_port_selector,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1,
    CodingHostedSnapshotProjectionV1,
)
from loushang.apphost.integrations.session_control import (
    CodingHostedSessionBindingV1,
    CodingHostedSessionV1,
    _ExecutionSessionServiceAdapter,
    _ForegroundExecutionPublication,
)
from loushang.apphost.integrations.session_control import (
    HostedResumeSubjectControl as HostedResumeSubjectControl,
)
from loushang.apphost.integrations.session_control import (
    HostedResumeSubjectScope as HostedResumeSubjectScope,
)
from loushang.apphost.integrations.session_control import (
    _HostedGoalInvocation as _HostedGoalInvocation,
)
from loushang.apphost.integrations.session_control import (
    _HostedMethodInvocation as _HostedMethodInvocation,
)
from loushang.apphost.integrations.session_control import (
    _HostedMethodPrompt as _HostedMethodPrompt,
)
from loushang.apphost.integrations.session_control import (
    _require_current_coding_hosted_resume_subject as _require_current_coding_hosted_resume_subject,
)
from loushang.apphost.integrations.session_control import (
    current_coding_hosted_resume_subject as current_coding_hosted_resume_subject,
)
from loushang.apphost.integrations.session_control import (
    current_coding_hosted_resume_submission_id as current_coding_hosted_resume_submission_id,
)
from loushang.apphost.integrations.session_product import (
    _owns_execution_projection as _owns_execution_projection,
)
from loushang.appservice.execution_registry import ExecutionLimitsV1
from loushang.appservice.execution_service import (
    HostedExecutionServiceBindingV1,
)

from ._session_commands import CodingHostedSessionCommands
from .execution_goal import _HostedExecutionGoal
from .resume import CodingDeferredHostedSessionV1
from .session import CodingHostedHistoryBindingV1, CodingRealHostedSessionV1

if TYPE_CHECKING:
    from .application import _LeasedCodingHostedBinding


class CodingHostedExecutionSessionV1(
    _ExecutionSessionServiceAdapter[
        CodingHostedSnapshotProjectionV1,
        CodingHostedEventProjectionV1,
        CodingRealHostedSessionV1 | CodingDeferredHostedSessionV1,
    ],
    CodingHostedSessionV1,
    _HostedExecutionGoal,
):
    """Own the optional capability and the legacy surface on one real binding.

    The caller transfers exclusive binding ownership. No second Hosted adapter
    or direct input driver may run against that same AgentSession concurrently.
    """

    _detached_goal_type = CodingDeferredHostedSessionV1

    def __init__(
        self,
        binding: CodingRealHostedSessionV1 | CodingDeferredHostedSessionV1,
        *,
        owner: CodingHostedSessionBindingV1 | None = None,
    ) -> None:
        if type(binding) not in {CodingRealHostedSessionV1, CodingDeferredHostedSessionV1}:
            raise TypeError("execution requires a Coding Product binding")
        if owner is not None:
            from .application import _LeasedCodingHostedBinding

        super().__init__(
            binding, owner=owner,
            live=binding if type(binding) is CodingRealHostedSessionV1 else None,
            lease_owner_type=_LeasedCodingHostedBinding if owner is not None else None,
        )

    def _allows_interactive_goal(self) -> bool:
        return type(self) is CodingHostedExecutionSessionV1

    def _session_commands(self) -> CodingHostedSessionCommands | None:
        binding = self._product_binding
        active = binding._active if isinstance(binding, CodingDeferredHostedSessionV1) else binding
        return CodingHostedSessionCommands(active._session) if active is not None else None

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
    _LeasedCodingHostedBinding
] = _ForegroundExecutionPublication(
    history_type=CodingHostedHistoryBindingV1,
    execution_types=(CodingRealHostedSessionV1, CodingDeferredHostedSessionV1),
    publish_history=lambda owner: CodingHostedSessionV1(owner, execution_submission=True),
    publish_execution=CodingHostedExecutionSessionV1,
)


__all__ = ["CodingHostedExecutionSessionV1"]
