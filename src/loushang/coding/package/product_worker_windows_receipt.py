"""Product-owned Windows Worker receipt issuance for one selected Session."""

from __future__ import annotations

from loushang.harness.package_product._coding_worker_windows_installed_backend import (
    CodingWindowsWorkerInstalledBackendV1 as CodingWindowsWorkerInstalledBackendV1,
)
from loushang.harness.package_product._worker_product_authority import (
    _CodingWindowsWorkerReceiptCustody,
    _WindowsWorkerPreparationBindings,
)

from .product_worker_receipt import _CodingWorkerReceiptInputs


class CodingWindowsWorkerProductReceiptOwner(
    _CodingWorkerReceiptInputs, _CodingWindowsWorkerReceiptCustody,
):
    """Issue and recheck through the original Windows Product authority."""

    def _worker_preparation(self) -> _WindowsWorkerPreparationBindings:
        from .product_worker_windows_payload import _WINDOWS_PREPARATION

        return _WINDOWS_PREPARATION


__all__ = [
    "CodingWindowsWorkerProductReceiptOwner",
]
