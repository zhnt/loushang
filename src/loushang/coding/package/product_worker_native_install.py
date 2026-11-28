"""Coding entry adapters for approved Linux H6 Product release custody."""

from __future__ import annotations

from importlib.metadata import version

from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner as PosixLocalWheelProductSessionOwner,
)

from .product_worker_installed_native import (
    CodingProductInstalledWorkerReleaseReader as CodingProductInstalledWorkerReleaseReader,
)
from .product_worker_installed_native import _product_native_release_custody
from .product_worker_native_approval import (
    CodingWorkerNativeApprovalJournal as CodingWorkerNativeApprovalJournal,
)
from .product_worker_native_approval import (
    CodingWorkerNativeReleaseApprovalV1 as CodingWorkerNativeReleaseApprovalV1,
)
from .product_worker_native_approval import (
    CodingWorkerNativeReleaseReviewV1 as CodingWorkerNativeReleaseReviewV1,
)


def _wheel_version() -> str:
    return version("loushang")


_RELEASE_INSTALL = _product_native_release_custody(wheel_version=_wheel_version)
review_coding_product_worker_native_release = _RELEASE_INSTALL.review
install_coding_product_worker_native_release = _RELEASE_INSTALL.install
repair_coding_product_worker_native_release = _RELEASE_INSTALL.repair
