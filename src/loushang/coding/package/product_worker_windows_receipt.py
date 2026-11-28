"""Product-owned Windows Worker receipt issuance for one selected Session."""

from __future__ import annotations

from loushang.harness.package_product._windows_worker_backend_release import (
    _WindowsBackendInstalledMethods,
)
from loushang.harness.package_product._worker_product_authority import (
    _WindowsWorkerPreparationBindings,
    _WindowsWorkerProductReceiptAuthority,
    _WorkerPayloadCustody,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeActivationError,
)
from loushang.harness.plugin_management.package_product import (
    PackageProductRuntimeReadError,
)

from .product_worker_policy import CodingWorkerPolicySelectionError
from .product_worker_receipt import (
    CodingWorkerReceiptError,
    CodingWorkerReceiptRecordV1,
    CodingWorkerSelectedPayloadV1,
    _CodingWorkerReceiptAuthority,
)
from .product_worker_receipt import (
    CodingWorkerSessionDiscoveryReadPort as CodingWorkerSessionDiscoveryReadPort,
)
from .product_worker_windows_installed_backend import (
    CodingWindowsWorkerInstalledBackendError,
    CodingWindowsWorkerInstalledBackendReader,
    read_coding_windows_worker_installed_backend_release,
)
from .product_worker_windows_opt_in_owner import CodingWindowsWorkerProductOptInOwner
from .product_worker_windows_receipt_journal import CodingWindowsWorkerReceiptJournal


class CodingWindowsWorkerProductReceiptOwner(
    _WindowsWorkerProductReceiptAuthority[
        CodingWorkerReceiptRecordV1, CodingWorkerSelectedPayloadV1
    ],
    _CodingWorkerReceiptAuthority,
):
    """Keep original admission/data construction; all fixed custody is Core."""

    _receipt_factory_label = "Windows Worker"

    _stale_derivation_errors = (
        CodingWorkerPolicySelectionError,
        CodingWorkerReceiptError,
        CodingWindowsWorkerInstalledBackendError,
        PackageProductRuntimeActivationError,
        PackageProductRuntimeReadError,
        OSError,
        ValueError,
    )

    _opt_in: CodingWindowsWorkerProductOptInOwner
    _receipt_source_trust_class = "local-worker-candidate"
    _receipt_opt_in_factory = staticmethod(CodingWindowsWorkerProductOptInOwner)
    _receipt_native_factory = staticmethod(CodingWindowsWorkerInstalledBackendReader)
    _receipt_journal_factory = staticmethod(CodingWindowsWorkerReceiptJournal)

    __init__ = _WindowsWorkerProductReceiptAuthority._initialize_receipt_owner

    def _worker_preparation(self) -> _WindowsWorkerPreparationBindings:
        from .worker_preparation_inputs import _WINDOWS_PREPARATION

        return _WINDOWS_PREPARATION

    def _worker_payload_custody(self) -> _WorkerPayloadCustody:
        from .product_worker_windows_payload import _PAYLOAD_PROGRAM

        return _PAYLOAD_PROGRAM

    def _read_backend(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> _WindowsBackendInstalledMethods:
        return read_coding_windows_worker_installed_backend_release(product)


open_coding_windows_product_selected_worker_receipt_owner = (
    CodingWindowsWorkerProductReceiptOwner._open_selected
)


def read_coding_windows_product_worker_receipt_record(
    product: WindowsLocalWheelProductSessionOwner, *, receipt_fingerprint: str
) -> CodingWorkerReceiptRecordV1 | None:
    """Read an exact persisted Product receipt without a Session runtime."""

    return CodingWindowsWorkerProductReceiptOwner._read_retained_receipt(
        product, receipt_fingerprint=receipt_fingerprint
    )


__all__ = [
    "CodingWindowsWorkerProductReceiptOwner",
    "open_coding_windows_product_selected_worker_receipt_owner",
    "read_coding_windows_product_worker_receipt_record",
]
