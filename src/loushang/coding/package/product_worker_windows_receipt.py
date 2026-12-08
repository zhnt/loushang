"""Product-owned Windows Worker receipt issuance for one selected Session."""

from __future__ import annotations

from loushang.harness.package_product._coding_windows_worker_retirement import (
    _CodingWindowsWorkerCleanupEvidence,
)
from loushang.harness.package_product._coding_worker_windows_installed_backend import (
    CodingWindowsWorkerInstalledBackendV1 as CodingWindowsWorkerInstalledBackendV1,
)
from loushang.harness.package_product._worker_product_authority import (
    _CodingWindowsWorkerReceiptCustody,
    _WindowsWorkerPreparationBindings,
    bind_coding_windows_worker_preparation,
)
from loushang.harness.sdk_surface import _restore_identity

from .product_worker_receipt import _CodingWorkerReceiptInputs


class CodingWindowsWorkerProductReceiptOwner(
    _CodingWorkerReceiptInputs, _CodingWindowsWorkerReceiptCustody,
):
    """Issue and recheck through the original Windows Product authority."""

    def _worker_preparation(self) -> _WindowsWorkerPreparationBindings:
        return _WINDOWS_PREPARATION


class CodingWindowsWorkerCleanupEvidenceAuthority(
    _CodingWindowsWorkerCleanupEvidence[CodingWindowsWorkerProductReceiptOwner],
):
    _cleanup_receipt_owner_type = CodingWindowsWorkerProductReceiptOwner


_restore_identity(
    CodingWindowsWorkerCleanupEvidenceAuthority, __name__,
    "loushang.coding.package.product_worker_windows_cleanup_evidence", set(),
)

_WINDOWS_PREPARATION = bind_coding_windows_worker_preparation(
    evidence=CodingWindowsWorkerCleanupEvidenceAuthority,
    receipt_owner_type=CodingWindowsWorkerProductReceiptOwner,
)


__all__ = [
    "CodingWindowsWorkerProductReceiptOwner",
]
