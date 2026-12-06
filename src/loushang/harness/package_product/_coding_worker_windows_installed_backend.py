"""Product-private custody of one approved Windows Worker backend Wheel.

The retained Wheel is a source fact, not a launch receipt. Every read rejoins
the current Product approval and the actual installed Python/Hosting material.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_worker_native_approval import (
    CodingWorkerNativeApprovalError,
)
from loushang.harness.package_product._coding_worker_windows_backend_release import (
    _MAX_WHEEL_BYTES,
    CodingWindowsWorkerBackendMaterialReviewV1,
)
from loushang.harness.package_product._coding_worker_windows_native_approval_owner import (
    CodingWindowsWorkerNativeApprovalOwner,
)
from loushang.harness.package_product._windows_worker_backend_release import (
    _InstalledWindowsWorkerBackendReader,
    _WindowsBackendInstalledMethods,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    CodingWindowsPrivateReceiptError,
    _receipt_io,
)
from loushang.harness.resources.packages.plugin_lifecycle.wheel import (
    PackageWheelVerificationError,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._native_approval import (
    CodingWorkerNativeReleaseReviewV1,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerNativeClosureV1,
)
from loushang.hosting.windows_backend_material import (
    WindowsBackendMaterialExpectationV1 as WindowsBackendMaterialExpectationV1,
)

_NAME = "worker-native-backend-release-v1.whl"


class CodingWindowsWorkerInstalledBackendError(RuntimeError):
    """The approved Product source is absent, stale, or incomplete."""


@compatibility_record
class CodingWindowsWorkerInstalledBackendV1(_WindowsBackendInstalledMethods):
    review: CodingWorkerNativeReleaseReviewV1

    def native_closure(self) -> CodingWorkerNativeClosureV1:
        """Bind the reviewed backend and approval generation as native facts."""

        return self._current_native_closure(CodingWorkerNativeClosureV1)


class CodingWindowsWorkerInstalledBackendReader(
    _InstalledWindowsWorkerBackendReader[CodingWorkerNativeClosureV1]
):
    """Product-bound native closure port; this grants no launch authority."""

    _require_product = staticmethod(CodingWindowsWorkerBackendMaterialReviewV1._require_current_product)
    _read_native_closure = staticmethod(
        lambda product: read_coding_windows_worker_installed_backend_release(
            product
        ).native_closure()
    )

    def current_closure(self) -> CodingWorkerNativeClosureV1:
        return self._current_closure()


def install_coding_windows_worker_backend_release(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    loushang_wheel: bytes,
    review_id: str,
) -> CodingWindowsWorkerInstalledBackendV1:
    """Publish an independently approved, exact Wheel once in Product state."""
    return CodingWindowsWorkerInstalledBackendV1._install(
        product, loushang_wheel=loushang_wheel, review_id=review_id
    )


def read_coding_windows_worker_installed_backend_release(
    product: WindowsLocalWheelProductSessionOwner,
) -> CodingWindowsWorkerInstalledBackendV1:
    """Recheck Product custody, native material, and approval on every read."""
    return CodingWindowsWorkerInstalledBackendV1._read(product)


__all__ = [
    "CodingWindowsWorkerInstalledBackendError",
    "CodingWindowsWorkerInstalledBackendV1",
    "CodingWindowsWorkerInstalledBackendReader",
    "install_coding_windows_worker_backend_release",
    "read_coding_windows_worker_installed_backend_release",
]


CodingWindowsWorkerInstalledBackendV1._material_type = (
    CodingWindowsWorkerBackendMaterialReviewV1
)
CodingWindowsWorkerInstalledBackendV1._approval_owner_type = (
    CodingWindowsWorkerNativeApprovalOwner
)
CodingWindowsWorkerInstalledBackendV1._receipt_io = _receipt_io
CodingWindowsWorkerInstalledBackendV1._release_name = _NAME
CodingWindowsWorkerInstalledBackendV1._wheel_limit = _MAX_WHEEL_BYTES
CodingWindowsWorkerInstalledBackendV1._failure = (
    CodingWindowsWorkerInstalledBackendError
)
CodingWindowsWorkerInstalledBackendV1._read_errors = (
    CodingWindowsPrivateReceiptError,
    CodingWorkerNativeApprovalError,
    PackageWheelVerificationError,
    ImportError,
    OSError,
    TypeError,
    ValueError,
)


_seen_exports: set[int] = set()
for _export in (
    CodingWindowsWorkerInstalledBackendError,
    CodingWindowsWorkerInstalledBackendV1,
    CodingWindowsWorkerInstalledBackendReader,
    install_coding_windows_worker_backend_release,
    read_coding_windows_worker_installed_backend_release,
):
    _restore_identity(_export, __name__, "loushang.coding.package_product_worker_windows_installed_backend", _seen_exports)
