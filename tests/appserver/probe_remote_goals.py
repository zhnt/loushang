"""Explicit Python client coverage for the existing optional Goal contract."""

import asyncio

import pytest

from loushang.appserver.execution import model as m
from loushang.appserver.execution.codec import decode_call, encode_call
from loushang.appserver.execution.remote import RemoteExecutionClientV1
from loushang.appserver.protocol import (
    AppServiceError,
    InvalidAppMessageError,
    SessionSnapshotRequestV1,
)

from .test_execution_protocol import IDENTITY


def test_independent_goal_mappings_and_receipts():
    op = m.ExecutionOperationV1
    scope = SessionSnapshotRequestV1("attachment", 1, "member"), "instance"
    state = m.ExecutionStateV1("execution", m.ExecutionStatusV1.ACCEPTED, 1)
    record = m.ExecutionRecordV1("instance", IDENTITY, "submission", state)
    progress = m.ExecutionGoalProgressV1(
        "execution", "present", "goal", "paused", "model_budget", "not_checked", False, 1, 2, 1,
        (m.ExecutionGoalBatchV1("batch", None, False, None, True),),
    )
    command = m.InteractiveGoalCommandV1("goal", "command", "run")
    other = m.InteractiveGoalCommandViewV1("different", "run", "running")
    recovery = m.InteractiveGoalRecoveryV1("absent", "no_goal")
    calls = []

    async def send(build, kind, control, missing):
        call = decode_call(encode_call(build("1")))
        calls.append(call.operation)
        assert (call.control, call.expected_instance_id) == scope
        assert control == (call.operation not in {op.GOAL_START, op.GOAL_PROGRESS})
        assert missing == (call.operation == op.FIND)
        if call.operation == op.GOAL_PROGRESS:
            assert call.include_goal_batches
            return progress
        if call.operation == op.INTERACTIVE_GOAL_COMMAND:
            return m.InteractiveGoalViewV1("present", "goal", "active", 1, 1, False, other)
        if call.operation == op.INTERACTIVE_GOAL_RECOVERY:
            return recovery
        return record

    async def run():
        legacy = RemoteExecutionClientV1("instance", send)
        with pytest.raises(AppServiceError):
            await legacy.interactive_goal_status(*scope)
        assert not calls
        remote = RemoteExecutionClientV1("instance", send, goals_negotiated=True)
        assert await remote.goal_start(*scope, "submission") == record
        assert await remote.goal_find(*scope, "submission") == record
        assert await remote.goal_progress(*scope, "execution") == progress
        assert await remote.interactive_goal_recovery(*scope) == recovery
        with pytest.raises(InvalidAppMessageError):
            await remote.goal_progress(*scope, "other")
        with pytest.raises(InvalidAppMessageError):
            await remote.control_interactive_goal(*scope, command)
        with pytest.raises(InvalidAppMessageError):
            await remote.goal_start(*scope, "wrong")
        assert calls == [op.GOAL_START, op.FIND, op.GOAL_PROGRESS, op.INTERACTIVE_GOAL_RECOVERY,
                         op.GOAL_PROGRESS, op.INTERACTIVE_GOAL_COMMAND, op.GOAL_START]

    asyncio.run(run())
