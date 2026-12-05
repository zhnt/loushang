"""Opt-in application-local hosted Method execution on the AppHost-owned Session."""

from __future__ import annotations

from typing import cast

from loushang.apphost.integrations.session_control import _HostedFixedMethodExecution
from loushang.appservice.execution_registry import ExecutionLimitsV1
from loushang.appservice.execution_service import HostedExecutionServiceBindingV1
from loushang.coding.adapters.harnesswork import CODING_WORK_PROFILE
from loushang.coding.hosted._method_config import (
    CodingHostedMethodV1 as CodingHostedMethodV1,
)
from loushang.coding.hosted._method_work import MethodInvocation, MethodPrompt
from loushang.coding.hosted.execution import CodingHostedExecutionSessionV1
from loushang.coding.hosted.service_adapter import CodingHostedSessionBindingV1
from loushang.coding.hosted.session import CodingRealHostedSessionV1
from loushang.coding.session.agent_session import AgentSession


class CodingHostedMethodSessionV1(_HostedFixedMethodExecution, CodingHostedExecutionSessionV1):
    _method_invocation_type = MethodInvocation
    _method_prompt_type = MethodPrompt

    def __init__(
        self, binding: CodingRealHostedSessionV1, method: CodingHostedMethodV1,
        *, owner: CodingHostedSessionBindingV1 | None = None,
    ) -> None:
        if type(binding) is not CodingRealHostedSessionV1 or type(method) is not CodingHostedMethodV1:
            raise TypeError("hosted Method requires a fresh real Coding binding and fixed selection")
        super().__init__(binding, owner=owner)
        self._bind_fixed_method(
            method,
            read_session=lambda: cast(AgentSession, binding.control),
            execution_available=lambda: binding.execution_available,
            profile=CODING_WORK_PROFILE,
        )


def create_coding_method_service_binding(
    application_id: str, *, service_instance_id: str | None = None,
    limits: ExecutionLimitsV1 = ExecutionLimitsV1(active=1, submissions=8),
) -> HostedExecutionServiceBindingV1:
    """Fixed-Method SDK profile; default prompt services are unaffected."""
    def select(port):  # type: ignore[no-untyped-def]
        return port if isinstance(port, CodingHostedMethodSessionV1) else None

    return HostedExecutionServiceBindingV1._for_profile(
        application_id, select, service_instance_id=service_instance_id,
        limits=limits, select_work_port=select,
    )
