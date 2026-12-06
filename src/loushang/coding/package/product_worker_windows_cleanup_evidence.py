"""Read-only Product evidence for a normally closed Windows C5 attempt.

The C5 boot-identity slot binds this authority to the original Product runtime
incarnation. It does not claim an OS boot observation or authorize changed-boot
or orphan-lease recovery. Those paths require separate offline authority.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerOrphanRuntimeReviewV1,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    _HISTORY_INVENTORY,
)
from loushang.harness.package_product._windows_worker_recovery import (
    WindowsProductWorkerCleanupEvidence,
)
from loushang.harness.worker._windows_provisioning_journal import (
    WindowsWorkerProvisioningAttemptV1,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)

from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner

_AUTHORITY_ID = "coding.windows-worker.cleanup-evidence.v2"
_AUTHORITY_FINGERPRINT = sha256(
    b"loushang.coding.windows-worker.cleanup-evidence/v2"
).hexdigest()


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerLiveCleanupReviewV1:
    """One live-runtime read; no field grants cleanup or Package GC."""

    runtime: CodingWindowsWorkerOrphanRuntimeReviewV1
    native: WindowsWorkerProvisioningAttemptV1 | None
    activation: CodingProductWorkerRetainedAttemptV1 | None


class CodingWindowsWorkerCleanupEvidenceAuthority(
    WindowsProductWorkerCleanupEvidence[
        CodingWindowsWorkerProductReceiptOwner,
        CodingWindowsWorkerLiveCleanupReviewV1,
    ]
):
    """Reopen an exact native, Supervisor, receipt, and C5 settlement join."""

    _review_type = CodingWindowsWorkerLiveCleanupReviewV1
    authority_id = _AUTHORITY_ID
    authority_fingerprint = _AUTHORITY_FINGERPRINT
    _cleanup_product_id = "coding"
    _cleanup_receipt_owner_type = CodingWindowsWorkerProductReceiptOwner
    _cleanup_histories = _HISTORY_INVENTORY
    _host_domain = "coding-windows-store:"
    _runtime_domain = "coding-windows-runtime:"

__all__ = [
    "CodingWindowsWorkerCleanupEvidenceAuthority",
    "CodingWindowsWorkerLiveCleanupReviewV1",
]
