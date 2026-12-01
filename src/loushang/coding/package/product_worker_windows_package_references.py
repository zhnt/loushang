"""Guarded Package lease and backup closure for Windows Worker history.

This is a read-only Product preflight input. It does not publish a checkpoint,
switch journal ownership, or authorize deletion of retained source bytes.
"""

from __future__ import annotations

from loushang.harness.package_product._windows_worker_references import (
    _WindowsPackageReferenceMethods,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)

from .product_backup_types import (
    CodingWorkerBackupReferenceObservationV1,
)
from .product_worker_windows_desired_references import (
    CodingWindowsWorkerDesiredReferenceReviewV1,
)
from .product_worker_windows_history_join import (
    CodingWindowsWorkerHistorySemanticJoinV1,
)


@compatibility_record
class CodingWindowsWorkerPackageReferenceReviewV1(_WindowsPackageReferenceMethods):
    _desired_type = CodingWindowsWorkerDesiredReferenceReviewV1
    _join_type = CodingWindowsWorkerHistorySemanticJoinV1
    """One guarded reference set, with no history retirement authority."""

    _backup_observation_type = CodingWorkerBackupReferenceObservationV1



def review_coding_windows_worker_package_references(
    product: WindowsLocalWheelProductSessionOwner,
) -> CodingWindowsWorkerPackageReferenceReviewV1:
    """Capture all preflight inputs while Package and Product guards stay held."""

    from .product_worker_windows_checkpoint import _HISTORY_COMMANDS

    return _HISTORY_COMMANDS.review_references(product)


__all__ = [
    "CodingWindowsWorkerPackageReferenceReviewV1",
    "review_coding_windows_worker_package_references",
]
