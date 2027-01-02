"""Authority inputs and binder contract for a scoped workspace process launcher."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import Protocol

from loushang.harness.approval import ApprovalResolver, approval_actor_id
from loushang.harness.authorization import (
    EffectiveExecutionProfile,
    ExecutionProfileProvider,
    select_execution_profile,
)
from loushang.harness.policy import PolicyEvaluator
from loushang.harness.sdk_surface import _restore_module_identities

from .types import AuthorizedProcessLauncher

ProcessAuditSink = Callable[
    [Mapping[str, object]],
    Awaitable[None] | None,
]


@dataclass(frozen=True, slots=True)
class ProcessExecutionScope:
    """Immutable non-model authority bound to one process launcher."""

    policy_evaluator: PolicyEvaluator | None = field(default=None, repr=False)
    approval_resolver: ApprovalResolver | None = field(default=None, repr=False)
    audit_sink: ProcessAuditSink | None = field(default=None, repr=False)
    execution_profile_ceiling: EffectiveExecutionProfile | None = None
    require_approval: bool = False
    execution_profile_provider: ExecutionProfileProvider | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.audit_sink is not None and not callable(self.audit_sink):
            raise TypeError("process execution scope audit sink must be callable")
        if self.execution_profile_ceiling is not None and not isinstance(
            self.execution_profile_ceiling,
            EffectiveExecutionProfile,
        ):
            raise TypeError(
                "process execution scope ceiling must be an EffectiveExecutionProfile"
            )
        if type(self.require_approval) is not bool:
            raise TypeError("process execution scope require_approval must be a bool")
        if self.execution_profile_provider is not None and self.execution_profile_ceiling is None:
            raise ValueError("live process selection requires an execution ceiling")

    def effective_execution_profile(self) -> EffectiveExecutionProfile | None:
        if self.execution_profile_ceiling is None:
            return None
        return select_execution_profile(self.execution_profile_ceiling, self.execution_profile_provider)

    @property
    def actor_id(self) -> str:
        return approval_actor_id(self.approval_resolver)


class ProcessLauncherBinder(Protocol):
    """Bind one authorized launcher to its admitted execution scope."""

    def bind_process_launcher(
        self,
        scope: ProcessExecutionScope,
    ) -> AuthorizedProcessLauncher: ...


_restore_module_identities(globals(), __name__, "loushang.harness.tools.process_hosting")
