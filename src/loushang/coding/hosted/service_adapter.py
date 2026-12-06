"""Coding-owned hosted Session adapter for the G11 AppService boundary."""

from __future__ import annotations

from pathlib import Path

from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1 as CodingHostedEventProjectionV1,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedSnapshotProjectionV1 as CodingHostedSnapshotProjectionV1,
)
from loushang.apphost.integrations.session_control import (
    CodingHostedSessionBindingV1 as CodingHostedSessionBindingV1,
)
from loushang.apphost.integrations.session_control import (
    CodingHostedSessionV1 as CodingHostedSessionV1,
)
from loushang.apphost.integrations.session_control import (
    ResumeInputLookupQueryV1 as ResumeInputLookupQueryV1,
)
from loushang.apphost.integrations.session_control import (
    ResumeInputLookupResultV1 as ResumeInputLookupResultV1,
)
from loushang.apphost.integrations.session_control import (
    _HostedInteractiveGoalExecution as _HostedInteractiveGoalExecution,
)
from loushang.apphost.integrations.session_control import (
    read_hosted_interactive_goal_recovery,
    unavailable_goal_recovery,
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

_MAX_JOURNAL_BYTES = 64 * 1024 * 1024
unavailable_recovery = unavailable_goal_recovery


def read_interactive_goal_recovery(directory: Path, session_id: str) -> InteractiveGoalRecoveryV1:
    from loushang.harnesswork.integrations.goal_store import _GOAL_STORE_OWNER_ID

    return read_hosted_interactive_goal_recovery(
        directory, session_id, owner_id=_GOAL_STORE_OWNER_ID, max_bytes=_MAX_JOURNAL_BYTES,
    )


__all__ = [
    "CodingHostedEventProjectionV1",
    "CodingHostedSessionBindingV1",
    "CodingHostedSessionV1",
    "CodingHostedSnapshotProjectionV1",
]
