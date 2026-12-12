"""Coding vocabulary bound to the shared Agent session Work adapter."""

from __future__ import annotations

from functools import partial

from loushang.channel.adapters.harnesswork import (
    SessionWorkChannelProfile,
    _run_profiled_session_work_channel,
)
from loushang.harnesswork.integrations.agent_session import (
    _create_profiled_agent_session_work_runtime,
    project_agent_runtime_event_to_work_facts,
)
from loushang.harnesswork.integrations.session import (
    SessionTurnExecutor,
    SessionWorkProfile,
)

CODING_WORK_PROFILE = SessionWorkProfile(
    domain="coding",
    operation_kind="SubmitCodingTurn",
)
CODING_WORK_CHANNEL_PROFILE = SessionWorkChannelProfile(
    product_name="Coding",
    domain=CODING_WORK_PROFILE.domain,
    operation_kind=CODING_WORK_PROFILE.operation_kind,
)

project_coding_runtime_event = project_agent_runtime_event_to_work_facts
create_coding_work_runtime = partial(
    _create_profiled_agent_session_work_runtime, CODING_WORK_PROFILE,
)
_create_coding_turn_executor = partial(
    SessionTurnExecutor, profile=CODING_WORK_PROFILE,
    project_event_facts=project_coding_runtime_event,
)


run_coding_work_channel = partial(
    _run_profiled_session_work_channel, CODING_WORK_CHANNEL_PROFILE, CODING_WORK_PROFILE,
)


__all__ = [
    "CODING_WORK_CHANNEL_PROFILE",
    "CODING_WORK_PROFILE",
    "create_coding_work_runtime",
    "project_coding_runtime_event",
    "run_coding_work_channel",
]
