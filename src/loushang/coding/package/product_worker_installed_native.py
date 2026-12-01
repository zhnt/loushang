"""Public Coding values and readers for an installed inert Linux H6 release."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from importlib.metadata import version
from pathlib import Path

from loushang.harness.package_product._linux_worker_native_release import (
    _InstalledLinuxWorkerReleaseReader,
    _LinuxReleaseRootReadBinding,
    _LinuxWorkerNativeReleaseCustody,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner as PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_worker_candidate import (
    ProductWorkerNativeLaunchMaterialFacts,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)

from .product_worker_native_approval import (
    CodingWorkerNativeApprovalError,
    CodingWorkerNativeApprovalJournal,
    CodingWorkerNativeReleaseApprovalV1,
    CodingWorkerNativeReleaseReviewV1,
)
from .product_worker_native_release import (
    CodingWorkerNativeReleaseError,
    _release_verifier,
)
from .product_worker_policy import CodingWorkerNativeClosureV1


@dataclass(frozen=True, slots=True)
class CodingWorkerNativeLaunchMaterialV1(ProductWorkerNativeLaunchMaterialFacts):
    """Verified Product locator for Hosting's descriptor-sealing capture.

    This is not a launch capability. Hosting must capture and verify the
    launcher descriptor, and the Worker receipt must still be current.
    """

    launcher_path: Path
    closure: CodingWorkerNativeClosureV1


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
        self._require_local_root(installation_root, gc_gate, label="Worker native installation")
        self._root = installation_root
        self._gc_gate = gc_gate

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


def _product_native_release_custody(
    *,
    wheel_version: Callable[[], str] | None = None,
) -> _CodingNativeReleaseCustody:
    if wheel_version is None:
        return _PRODUCT_NATIVE_RELEASE
    return replace(_PRODUCT_NATIVE_RELEASE, wheel_version=wheel_version)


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
