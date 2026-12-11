"""Product composition of original Goal/Work associations and source readers."""

from __future__ import annotations

from typing import Literal as Literal

from loushang.harnesswork.integrations.goal_store import GoalJournal as GoalJournal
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
    bind_goal_work_source_reader,
)
from loushang.harnesswork.integrations.goal_store import (
    goal_journal_path as goal_journal_path,
)
from loushang.harnesswork.integrations.transcript import (
    WorkTranscriptResolution as WorkTranscriptResolution,
)
from loushang.harnesswork.recording import WorkRecording as WorkRecording

from ._goal_calculator import POLICY_ID


def _supported_source_policy_ids() -> tuple[str, ...]:
    from ._goal_proposal import POLICY_ID as PLANNING_POLICY_ID
    from ._goal_repository_task import RepositoryTask

    return POLICY_ID, PLANNING_POLICY_ID, RepositoryTask.policy_id


def _source_selection_decoder():
    from ._goal_delegation_report import decode_selection

    return decode_selection


read_goal_work_sources = bind_goal_work_source_reader(
    policy_id=POLICY_ID,
    supported_policy_ids=_supported_source_policy_ids,
    selection_decoder=_source_selection_decoder,
    binding_namespace="coding-goal",
)
