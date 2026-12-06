"""Product composition of original Goal/Work associations and source readers."""

from __future__ import annotations

from pathlib import Path
from typing import Literal as Literal

from loushang.harness.transcript.source_reader import TranscriptSourceReader
from loushang.harnesswork.goal import GoalHeader
from loushang.harnesswork.integrations.goal_store import (
    GoalWorkSourceCleanupError as GoalWorkSourceCleanupError,
)
from loushang.harnesswork.integrations.goal_store import (
    GoalWorkSourceView as GoalWorkSourceView,
)
from loushang.harnesswork.integrations.goal_store import (
    _goal_work_facts as _goal_work_facts,
)
from loushang.harnesswork.integrations.goal_store import (
    _read_cold_goal_work_sources,
)
from loushang.harnesswork.integrations.transcript import (
    WorkTranscriptResolution as WorkTranscriptResolution,
)
from loushang.harnesswork.recording import WorkRecording as WorkRecording

from ._goal_calculator import POLICY_ID
from ._goal_store import GoalJournal as GoalJournal
from ._goal_store import goal_journal_path as goal_journal_path


async def read_goal_work_sources(
    *,
    data_root: Path,
    session_id: str,
    goal_id: str,
    reader: TranscriptSourceReader,
) -> tuple[GoalWorkSourceView, ...]:
    """Cold-read original sources after stopping all writers.

    The caller owns the authorized reader and must await its aclose(), retaining
    it and its dependencies for retry if cleanup fails. This function neither
    creates nor closes that reader, and never starts a Session or executor.
    GoalWorkSourceCleanupError retains this function's own journal if closing
    that separate owner fails; its owner.close() must be retried before reopening.
    """
    return await _read_cold_goal_work_sources(
        data_root=data_root, policy_id=POLICY_ID,
        session_id=session_id,
        goal_id=goal_id,
        reader=reader,
        supported_headers=lambda: _supported_source_headers(session_id),
        selection_decoder=_source_selection_decoder,
        binding_namespace="coding-goal",
    )


def _supported_source_headers(session_id: str) -> tuple[GoalHeader, ...]:
    from ._goal_proposal import POLICY_ID as PLANNING_POLICY_ID
    from ._goal_repository_task import RepositoryTask

    return (
        GoalHeader(session_id, session_id, POLICY_ID),
        GoalHeader(session_id, session_id, PLANNING_POLICY_ID),
        GoalHeader(session_id, session_id, RepositoryTask.policy_id),
    )


def _source_selection_decoder():
    from ._goal_delegation_report import decode_selection

    return decode_selection
