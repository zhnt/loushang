"""Coding-owned hosted Session adapter for the G11 AppService boundary."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Protocol

from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1 as CodingHostedEventProjectionV1,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedSnapshotProjectionV1 as CodingHostedSnapshotProjectionV1,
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
    SessionEventKindV1 as SessionEventKindV1,
)
from loushang.appserver.protocol import (
    TranscriptRecordV1 as TranscriptRecordV1,
)
from loushang.appserver.protocol import (
    UserChoicePromptV1 as UserChoicePromptV1,
)
from loushang.appservice.resume_ports import (
    ResumeInputLookupQueryV1,
    ResumeInputLookupResultV1,
)
from loushang.coding.composition.plan import CODING_PRODUCT_ID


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
