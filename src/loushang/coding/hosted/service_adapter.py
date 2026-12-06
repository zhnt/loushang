"""Coding-owned hosted Session adapter for the G11 AppService boundary."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from loushang.apphost.integrations._session_projection import (
    require_hosted_event_projection,
    require_hosted_snapshot_projection,
)
from loushang.apphost.integrations.session_control import (
    _HostedBinding,
    _SessionServiceAdapter,
    read_hosted_interactive_goal_recovery,
    unavailable_goal_recovery,
)
from loushang.apphost.integrations.session_control import (
    _HostedInteractiveGoalExecution as _HostedInteractiveGoalExecution,
)
from loushang.appserver.execution.model import InteractiveGoalRecoveryV1
from loushang.appserver.protocol import (
    SessionEventKindV1,
    TranscriptRecordV1,
    UserChoicePromptV1,
)
from loushang.appservice.resume_ports import (
    ResumeInputLookupQueryV1,
    ResumeInputLookupResultV1,
)
from loushang.coding.composition.plan import CODING_PRODUCT_ID


@dataclass(frozen=True, slots=True)
class CodingHostedSnapshotProjectionV1:
    """Client-safe Product projection captured without exposing Product state."""

    title: str
    revision: int
    running: bool
    records: tuple[TranscriptRecordV1, ...] = ()
    truncated: bool = False
    user_choice: UserChoicePromptV1 | None = None

    def __post_init__(self) -> None:
        require_hosted_snapshot_projection(self, label="Coding")


@dataclass(frozen=True, slots=True)
class CodingHostedEventProjectionV1:
    """One bounded Product projection of a public Harness runtime event."""

    kind: SessionEventKindV1
    text: str | None = None
    interaction_id: str | None = None
    truncated: bool = False

    def __post_init__(self) -> None:
        require_hosted_event_projection(self, label="Coding")


class CodingHostedSessionBindingV1(
    _HostedBinding[CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1],
    Protocol,
):
    """Owned Product binding returned by canonical create/resume composition."""


class CodingHostedSessionV1(
    _SessionServiceAdapter[CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1]
):
    """Product identity/projections over the existing Session control bridge."""

    __slots__ = ()
    _product_id = CODING_PRODUCT_ID
    _product_label = "Coding"
    _snapshot_type = CodingHostedSnapshotProjectionV1
    _event_type = CodingHostedEventProjectionV1
    _remember_global_model = logging.getLogger(__name__)

    def __init__(self, binding: CodingHostedSessionBindingV1, *,
        execution_submission: bool = False,
    ) -> None:
        super().__init__(binding, execution_submission=execution_submission)

    async def lookup_resume_input(
        self, query: ResumeInputLookupQueryV1,
    ) -> ResumeInputLookupResultV1:
        """Adapt the optional Product observation; scoped service owns reads."""

        from loushang.harness.transcript._coding_resume_input_lookup import (
            CodingResumeInputLookupQueryV1,
            CodingResumeInputLookupResultV1,
        )

        return await self._lookup_resume_input(
            query, make_query=CodingResumeInputLookupQueryV1,
            result_type=CodingResumeInputLookupResultV1,
        )


_MAX_JOURNAL_BYTES = 64 * 1024 * 1024
unavailable_recovery = unavailable_goal_recovery


def read_interactive_goal_recovery(directory: Path, session_id: str) -> InteractiveGoalRecoveryV1:
    from loushang.coding.adapters._goal_store import _GOAL_STORE_OWNER_ID

    return read_hosted_interactive_goal_recovery(
        directory, session_id, owner_id=_GOAL_STORE_OWNER_ID, max_bytes=_MAX_JOURNAL_BYTES,
    )


__all__ = [
    "CodingHostedEventProjectionV1",
    "CodingHostedSessionBindingV1",
    "CodingHostedSessionV1",
    "CodingHostedSnapshotProjectionV1",
]
