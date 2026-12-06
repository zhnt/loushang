"""Coding vocabulary bound to the shared Agent session Work adapter."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime
from functools import partial
from typing import TextIO

from loushang.channel.adapters.harnesswork import (
    SessionWorkChannelProfile,
    run_active_session_work_channel,
)
from loushang.harness.session import JsonEventView
from loushang.harnesswork.event_log import EventLogBackend
from loushang.harnesswork.integrations.agent_session import (
    agent_work_utc_now,
    create_agent_session_work_runtime,
    project_agent_runtime_event_to_work_facts,
)
from loushang.harnesswork.integrations.session import (
    SessionPromptPort,
    SessionTurnExecutor,
    SessionWorkProfile,
    SessionWorkRuntime,
)
from loushang.harnesswork.integrations.transcript import WorkTranscriptSource
from loushang.harnesswork.types import WorkRecordingPolicy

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
_CODING_WORK_RUNTIME = partial(
    create_agent_session_work_runtime, profile=CODING_WORK_PROFILE,
)
_create_coding_turn_executor = partial(
    SessionTurnExecutor, profile=CODING_WORK_PROFILE,
    project_event_facts=project_coding_runtime_event,
)


def create_coding_work_runtime(
    *,
    session: SessionPromptPort,
    event_log: EventLogBackend,
    session_id: Callable[[], str] = lambda: "",
    clock: Callable[[], datetime] = agent_work_utc_now,
    cancellation_timeout: float | None = 30.0,
    transcript_source: WorkTranscriptSource | None = None,
    recording_policy: WorkRecordingPolicy | None = None,
) -> SessionWorkRuntime:
    return _CODING_WORK_RUNTIME(
        session=session,
        event_log=event_log,
        session_id=session_id,
        clock=clock,
        cancellation_timeout=cancellation_timeout,
        transcript_source=transcript_source,
        recording_policy=recording_policy,
    )


async def run_coding_work_channel(
    *,
    runtime: object,
    stdin: TextIO,
    stdout: TextIO,
    stderr: TextIO | None = None,
    event_view: JsonEventView = "full",
    event_select: Sequence[str] | str | None = None,
    work_event_log: EventLogBackend | None = None,
    work_runtime: SessionWorkRuntime | None = None,
) -> int:
    """Bind Coding's Work vocabulary to the shared Agent Channel host."""

    return await run_active_session_work_channel(
        runtime=runtime,
        profile=CODING_WORK_CHANNEL_PROFILE,
        build_work_runtime=CODING_WORK_PROFILE,
        stdin=stdin,
        stdout=stdout,
        stderr=stderr,
        event_view=event_view,
        event_select=event_select,
        work_event_log=work_event_log,
        work_runtime=work_runtime,
    )


__all__ = [
    "CODING_WORK_CHANNEL_PROFILE",
    "CODING_WORK_PROFILE",
    "create_coding_work_runtime",
    "project_coding_runtime_event",
    "run_coding_work_channel",
]
