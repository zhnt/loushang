"""Coding admission and value bindings for shared Windows C5 custody."""

from __future__ import annotations

from loushang.harness.package_product._worker_history_access import (
    bind_windows_worker_history_initializer,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._windows_product_journals import (
    WindowsActivationStateJournal,
)
from loushang.harness.worker.history._windows_product_journals import (
    _head_bytes as _head_bytes,
)


class CodingWindowsWorkerActivationStateJournal(
    WindowsActivationStateJournal[CodingProductWorkerRetainedAttemptV1]
):
    """Append and reopen C5 CAS revisions under the original Windows root."""

    _retained_type = CodingProductWorkerRetainedAttemptV1

    __init__ = bind_windows_worker_history_initializer(
        WindowsActivationStateJournal.__init__, product_id="coding",
        unavailable="Windows C5 state requires its Coding Product owner",
    )


__all__ = ["CodingWindowsWorkerActivationStateJournal"]


_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerActivationStateJournal,
):
    _restore_identity(_value, __name__, "loushang.coding.package_product_worker_windows_activation_state_journal", _seen)
