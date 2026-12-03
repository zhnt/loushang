"""Explicitly selected Coding execution port; default Hosted composition is unchanged."""

from __future__ import annotations

from secrets import token_hex
from typing import cast

from loushang.apphost.integrations.session_control import (
    _ExecutionSessionServiceAdapter,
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
from loushang.apphost.integrations.session_product import (
    _owns_execution_projection as _owns_execution_projection,
)
from loushang.appservice.execution_registry import ExecutionLimitsV1
from loushang.appservice.execution_service import HostedExecutionServiceBindingV1

from ._execution_work import (
    HostedResumeSubjectControl as HostedResumeSubjectControl,
)
from ._execution_work import (
    HostedResumeSubjectScope as HostedResumeSubjectScope,
)
from ._execution_work import (
    _require_current_coding_hosted_resume_subject as _require_current_coding_hosted_resume_subject,
)
from ._execution_work import (
    current_coding_hosted_resume_subject as current_coding_hosted_resume_subject,
)
from ._execution_work import (
    current_coding_hosted_resume_submission_id as current_coding_hosted_resume_submission_id,
)
from ._session_commands import CodingHostedSessionCommands
from .execution_goal import _HostedExecutionGoal
from .resume import CodingDeferredHostedSessionV1
from .service_adapter import (
    CodingHostedEventProjectionV1,
    CodingHostedSessionBindingV1,
    CodingHostedSessionV1,
    CodingHostedSnapshotProjectionV1,
)
from .session import CodingHostedHistoryBindingV1, CodingRealHostedSessionV1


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

def _select_coding_execution_port(port: object) -> CodingHostedExecutionSessionV1 | None:
    return port if isinstance(port, CodingHostedExecutionSessionV1) else None


def create_coding_execution_service_binding(
    application_id: str, *, service_instance_id: str | None = None,
    limits: ExecutionLimitsV1 = ExecutionLimitsV1(),
) -> HostedExecutionServiceBindingV1:
    """Explicit composition selection; create a fresh value per application instance."""
    return HostedExecutionServiceBindingV1(
        application_id, service_instance_id or token_hex(16),
        _select_coding_execution_port,
        limits,
    )


def create_leased_coding_execution_session(
    binding: object, owner: CodingHostedSessionBindingV1,
) -> CodingHostedSessionV1:
    if type(binding) is CodingHostedHistoryBindingV1:
        return CodingHostedSessionV1(owner, execution_submission=True)
    if type(binding) not in {
        CodingRealHostedSessionV1,
        CodingDeferredHostedSessionV1,
    }:
        raise TypeError("execution requires a Coding Product Session")
    return CodingHostedExecutionSessionV1(
        cast(CodingRealHostedSessionV1 | CodingDeferredHostedSessionV1, binding),
        owner=owner,
    )


__all__ = ["CodingHostedExecutionSessionV1"]
