"""Explicit canonical Coding application on the existing local listener owner.

No service discovery, directory initialization, daemon spawn or CLI activation.
The managed child still owns durable handoff and every shutdown phase.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path as Path

from loushang.apphost.integrations._coding_launch import (
    CodingManagedApplicationLaunchV1 as CodingManagedApplicationLaunchV1,
)
from loushang.apphost.integrations._coding_launch import (
    CodingManagedLocalLaunchV1 as CodingManagedLocalLaunchV1,
)
from loushang.apphost.integrations._coding_launch import (
    create_coding_managed_local_launch as create_coding_managed_local_launch,
)
from loushang.appserver.local_record import (
    LocalConnectionRecordV1 as LocalConnectionRecordV1,
)
from loushang.appservice.managed_mux import (
    ManagedMuxServiceBindingV1 as ManagedMuxServiceBindingV1,
)
from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1
from loushang.coding.hosted.local import CodingLocalCommandV1
from loushang.coding.hosted.managed.bootstrap import (
    create_coding_managed_attempt,
)


class CodingManagedLocalCommandV1(CodingLocalCommandV1):
    """Select only the managed attempt; inherit the original lifetime intact."""

    _launch_type = CodingManagedLocalLaunchV1
    _invalid_launch = "managed local command requires exact admitted launch facts"

    _uses_managed_launch = True

    @staticmethod
    def _load_attempt_factory() -> Callable[..., CodingHostedContinuityAttemptV1]:
        return create_coding_managed_attempt


__all__ = ["CodingManagedLocalLaunchV1", "CodingManagedLocalCommandV1", "create_coding_managed_local_launch"]
