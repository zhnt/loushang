"""Coding-owned hosted Session adapter for the G11 AppService boundary."""

from __future__ import annotations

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
    read_interactive_goal_recovery as read_interactive_goal_recovery,
)
from loushang.apphost.integrations.session_control import (
    unavailable_goal_recovery,
)
from loushang.appserver.protocol import (
    SessionEventKindV1 as SessionEventKindV1,
)
from loushang.appserver.protocol import (
    TranscriptRecordV1 as TranscriptRecordV1,
)
from loushang.appserver.protocol import (
    UserChoicePromptV1 as UserChoicePromptV1,
)

unavailable_recovery = unavailable_goal_recovery

__all__ = [
    "CodingHostedEventProjectionV1",
    "CodingHostedSessionBindingV1",
    "CodingHostedSessionV1",
    "CodingHostedSnapshotProjectionV1",
]
