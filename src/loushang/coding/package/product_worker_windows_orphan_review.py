"""Read-only Windows Product join for one crashed Worker runtime lease.

This review does not prove the original Job is empty or authorize a lease
repair, native cleanup, payload retirement, or another Worker launch.
"""

from __future__ import annotations

from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._windows_recovery import (
    _WindowsOrphanRuntimeReviewMethods,
)

from .product_worker_windows_recovery_inventory import (
    CodingWindowsWorkerRecoveryAttemptV1,
)


@history_record
class CodingWindowsWorkerOrphanRuntimeReviewV1(_WindowsOrphanRuntimeReviewMethods):
    """Observed identities only; every writeback needs a fresh native proof."""

    attempt: CodingWindowsWorkerRecoveryAttemptV1 | None
    receipt_record: CodingWorkerReceiptRecordV1 | None
    native_job_absent: bool | None = None


__all__ = [
    "CodingWindowsWorkerOrphanRuntimeReviewV1",
]
