"""Product-owned Windows Worker receipt issuance for one selected Session."""

from __future__ import annotations

from loushang.harness.package_product._worker_product_authority import (
    bind_coding_windows_receipt_owner,
)

from .product_worker_receipt import _WORKER_TRANSCRIPT_DISCOVERY

(
    CodingWindowsWorkerProductReceiptOwner,
    CodingWindowsWorkerCleanupEvidenceAuthority,
    _WINDOWS_PREPARATION,
) = bind_coding_windows_receipt_owner(_WORKER_TRANSCRIPT_DISCOVERY, module=__name__)


__all__ = [
    "CodingWindowsWorkerProductReceiptOwner",
]
