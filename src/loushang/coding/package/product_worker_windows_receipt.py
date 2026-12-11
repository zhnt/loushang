"""Product-owned Windows Worker receipt issuance for one selected Session."""

from __future__ import annotations

from loushang.harness.package_product._coding_worker_windows_installed_backend import (
    CodingWindowsWorkerInstalledBackendV1 as CodingWindowsWorkerInstalledBackendV1,
)
from loushang.harness.package_product._worker_product_authority import (
    _CodingWindowsWorkerReceiptCustody,
    bind_coding_windows_receipt_owner,
)

from .product_worker_receipt import _WORKER_TRANSCRIPT_DISCOVERY


class CodingWindowsWorkerProductReceiptOwner(_CodingWindowsWorkerReceiptCustody):
    """Issue and recheck through the original Windows Product authority."""

    _receipt_discovery = _WORKER_TRANSCRIPT_DISCOVERY


CodingWindowsWorkerCleanupEvidenceAuthority, _WINDOWS_PREPARATION = (
    bind_coding_windows_receipt_owner(CodingWindowsWorkerProductReceiptOwner)
)


__all__ = [
    "CodingWindowsWorkerProductReceiptOwner",
]
