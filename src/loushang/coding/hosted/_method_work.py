"""Coding's prepared Method and nominal step bindings for Hosted Work."""

from __future__ import annotations

from loushang.appservice.execution_contract import (
    ExecutionOutcomeV1 as ExecutionOutcomeV1,
)
from loushang.coding.hosted._execution_work import CodingExecutionWorkV1
from loushang.coding.hosted.execution import (
    _HostedMethodInvocation,
    _HostedMethodPrompt,
)


class _StepFailed(RuntimeError):
    pass


class MethodInvocation(_HostedMethodInvocation):
    _step_type = CodingExecutionWorkV1
    _step_failure = _StepFailed


class MethodPrompt(_HostedMethodPrompt):
    """Keep the original Method prompt adapter type."""
