"""Trusted real Coding composition for the explicit detachable local profile."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path as Path
from typing import ClassVar

from loushang.apphost.integrations._coding_launch import (
    CodingLocalLaunchV1 as CodingLocalLaunchV1,
)
from loushang.apphost.integrations._coding_stdio_launch import (
    CodingHostedLaunchV1 as CodingHostedLaunchV1,
)
from loushang.apphost.local import (
    _failed as _failed,
)
from loushang.apphost.local_application import (
    _LocalApplicationStartup,
)
from loushang.apphost.local_application import (
    _LocalLaunchFacts as _LocalLaunchFacts,
)
from loushang.coding.hosted.bootstrap import (
    create_coding_hosted_attempt,
)
from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1


class CodingLocalCommandV1(_LocalApplicationStartup):
    """Own startup until the ready AppHost deployment adopts the application.

    Before handoff, retain the G13 attempt and any late application. Afterwards
    AppHost is the only application-stop owner; this wrapper must not reset its
    budget, close the application separately, or stop it on client EOF.
    """

    _launch_type: ClassVar[type[_LocalLaunchFacts]] = CodingLocalLaunchV1
    _invalid_launch = "local command requires admitted launch facts"

    _budget_exceeds_bound = "Coding local budget exceeds profile bound"

    _session_execution = True

    @staticmethod
    def _load_attempt_factory() -> Callable[..., CodingHostedContinuityAttemptV1]:
        return create_coding_hosted_attempt

    _startup_error_prefix = "coding_local"


__all__ = ["CodingLocalLaunchV1", "CodingLocalCommandV1"]
