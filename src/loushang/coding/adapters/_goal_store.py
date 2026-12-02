"""Coding's path and owner-identity binding over the optional shared Goal store."""

from __future__ import annotations

from pathlib import Path

from loushang.foundation.platform_paths import resolve_platform_home
from loushang.harness.transcript.source_reader import TranscriptSourceReader
from loushang.harnesswork.goal import GoalHeader
from loushang.harnesswork.integrations.goal_store import JsonlGoalRecordStore
from loushang.harnesswork.integrations.goal_store import (
    goal_journal_path as goal_journal_path,
)
from loushang.harnesswork.integrations.goal_store import (
    is_goal_journal_filename as is_goal_journal_filename,
)

_GOAL_STORE_OWNER_ID = "coding-goal"


def open_goal_transcript_reader(session_file: Path, session_id: str) -> TranscriptSourceReader:
    return TranscriptSourceReader(
        session_file=session_file, conversation_id=session_id,
        store_state_root=resolve_platform_home() / "state/session-stores",
    )


class GoalJournal(JsonlGoalRecordStore):
    """Retain this owner before open; close even an unsuccessful admission."""

    def __init__(
        self, session_dir: Path, header: GoalHeader, *, read_only: bool = False
    ):
        super().__init__(
            goal_journal_path(session_dir, header.session_id),
            header,
            owner_id=_GOAL_STORE_OWNER_ID,
            read_only=read_only,
        )
