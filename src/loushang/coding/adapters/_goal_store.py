"""Compatibility imports for the shared Goal store."""

from __future__ import annotations

from loushang.harnesswork.integrations.goal_store import (
    _GOAL_STORE_OWNER_ID as _GOAL_STORE_OWNER_ID,
)
from loushang.harnesswork.integrations.goal_store import GoalJournal as GoalJournal
from loushang.harnesswork.integrations.goal_store import (
    goal_journal_path as goal_journal_path,
)
from loushang.harnesswork.integrations.goal_store import (
    is_goal_journal_filename as is_goal_journal_filename,
)
from loushang.harnesswork.integrations.goal_store import (
    open_goal_transcript_reader as open_goal_transcript_reader,
)
