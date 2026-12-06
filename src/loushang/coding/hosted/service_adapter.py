"""Coding-owned hosted Session adapter for the G11 AppService boundary."""

from __future__ import annotations

# isort: off
from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1,
    CodingHostedSnapshotProjectionV1,
)
from loushang.apphost.integrations.session_control import (
    CodingHostedSessionBindingV1,
    CodingHostedSessionV1,
    ResumeInputLookupQueryV1 as ResumeInputLookupQueryV1,
    ResumeInputLookupResultV1 as ResumeInputLookupResultV1,
    _HostedInteractiveGoalExecution as _HostedInteractiveGoalExecution,
    read_interactive_goal_recovery as read_interactive_goal_recovery,
    unavailable_goal_recovery,
)
from loushang.appserver.protocol import (
    SessionEventKindV1 as SessionEventKindV1,
    TranscriptRecordV1 as TranscriptRecordV1,
    UserChoicePromptV1 as UserChoicePromptV1,
)
# isort: on

unavailable_recovery = unavailable_goal_recovery

__all__ = [
    "CodingHostedEventProjectionV1",
    "CodingHostedSessionBindingV1",
    "CodingHostedSessionV1",
    "CodingHostedSnapshotProjectionV1",
]
