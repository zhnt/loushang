"""Public Coding values and readers for an installed inert Linux H6 release."""

from __future__ import annotations

from importlib.metadata import version
from pathlib import Path

from loushang.harness.package_product._coding_worker_native_approval import (
    CodingWorkerNativeApprovalError,
    CodingWorkerNativeApprovalJournal,
)
from loushang.harness.package_product._coding_worker_native_release import (
    CodingWorkerNativeReleaseError,
    _release_verifier,
)
from loushang.harness.package_product._linux_worker_native_release import (
    _InstalledLinuxWorkerReleaseReader,
    _LinuxReleaseRootReadBinding,
    _LinuxWorkerNativeReleaseCustody,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner as PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.worker.recovery.payload_records import (
    CodingWorkerNativeLaunchMaterialV1 as CodingWorkerNativeLaunchMaterialV1,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._native_approval import (
    CodingWorkerNativeReleaseApprovalV1,
    CodingWorkerNativeReleaseReviewV1,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerNativeClosureV1,
)


class CodingProductInstalledWorkerReleaseReader(
    _InstalledLinuxWorkerReleaseReader[CodingWorkerNativeLaunchMaterialV1]
):
    """Recheck Product's retained source Wheel and receipt on each read."""

    _read_launch_material = staticmethod(
        lambda root, product: _PRODUCT_NATIVE_RELEASE.current_launch_material(root, product)
    )

    def current_launch_material(self) -> CodingWorkerNativeLaunchMaterialV1:
        return self._current_launch_material()

    def current_closure(self) -> CodingWorkerNativeClosureV1:
        return self.current_launch_material().closure


class CodingLinuxInstalledWorkerReleaseReader(_LinuxReleaseRootReadBinding):
    """Reopen exact Wheel RECORD and native bytes under a private Product root."""

    def __init__(
        self, *, installation_root: Path, gc_gate: PluginPackageGcReservationJournal
    ) -> None:
        super().__init__(installation_root, gc_gate, label="Worker native installation")

    def current_closure(self) -> CodingWorkerNativeClosureV1:
        return _release_verifier().installed_closure(
            self._root, version_provider=_installed_version
        )


_CodingNativeReleaseCustody = _LinuxWorkerNativeReleaseCustody[
    CodingWorkerNativeReleaseApprovalV1,
    CodingWorkerNativeReleaseReviewV1,
    CodingWorkerNativeClosureV1,
    CodingWorkerNativeLaunchMaterialV1,
    CodingProductInstalledWorkerReleaseReader,
]


def _installed_version() -> str:
    return version("loushang")


_PRODUCT_NATIVE_RELEASE: _CodingNativeReleaseCustody = _LinuxWorkerNativeReleaseCustody(
    product_id="coding",
    product_label="Coding",
    trust_class="local-worker-candidate",
    approval_type=CodingWorkerNativeReleaseApprovalV1,
    approval_owner_type=CodingWorkerNativeApprovalJournal,
    review_factory=CodingWorkerNativeReleaseReviewV1.create,
    reader_factory=CodingProductInstalledWorkerReleaseReader,
    material_factory=CodingWorkerNativeLaunchMaterialV1,
    verifier=_release_verifier,
    error_type=CodingWorkerNativeReleaseError,
    approval_error_type=CodingWorkerNativeApprovalError,
    wheel_version=_installed_version,
    installed_version=_installed_version,
)

open_coding_product_installed_worker_release_reader = _PRODUCT_NATIVE_RELEASE.open_reader
verify_coding_product_native_release_root = _PRODUCT_NATIVE_RELEASE.verify_root
verify_coding_product_native_release_descriptor = _PRODUCT_NATIVE_RELEASE.verify_descriptor
read_coding_product_native_release_receipt = _PRODUCT_NATIVE_RELEASE.read_receipt


_seen_exports: set[int] = set()
for _export in (
    CodingProductInstalledWorkerReleaseReader,
    CodingLinuxInstalledWorkerReleaseReader,
    _installed_version,
):
    _restore_identity(_export, __name__, "loushang.coding.package_product_worker_installed_native", _seen_exports)
