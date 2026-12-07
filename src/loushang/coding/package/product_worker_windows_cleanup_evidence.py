"""Read-only Product evidence for a normally closed Windows C5 attempt.

The C5 boot-identity slot binds this authority to the original Product runtime
incarnation. It does not claim an OS boot observation or authorize changed-boot
or orphan-lease recovery. Those paths require separate offline authority.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerLiveCleanupReviewV1,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    _CodingWindowsWorkerCleanupEvidence,
)

from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner


class CodingWindowsWorkerCleanupEvidenceAuthority(
    _CodingWindowsWorkerCleanupEvidence[CodingWindowsWorkerProductReceiptOwner],
):
    """Reopen live cleanup evidence for the selected Coding receipt owner."""

    _cleanup_receipt_owner_type = CodingWindowsWorkerProductReceiptOwner


__all__ = [
    "CodingWindowsWorkerCleanupEvidenceAuthority",
    "CodingWindowsWorkerLiveCleanupReviewV1",
]
