"""Guarded Package lease and backup closure for Windows Worker history.

This is a read-only Product preflight input. It does not publish a checkpoint,
switch journal ownership, or authorize deletion of retained source bytes.
"""

from __future__ import annotations

from loushang.harness.package_product.private_data.topology import (
    CodingWorkerBackupReferenceObservationV1,
)
from loushang.harness.package_product.worker.windows.desired_references import (
    CodingWindowsWorkerDesiredReferenceReviewV1,
)
from loushang.harness.package_product.worker.windows.history_join import (
    CodingWindowsWorkerHistorySemanticJoinV1,
)
from loushang.harness.package_product.worker.windows.references import (
    _WindowsPackageReferenceMethods,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@compatibility_record
class CodingWindowsWorkerPackageReferenceReviewV1(_WindowsPackageReferenceMethods):
    _desired_type = CodingWindowsWorkerDesiredReferenceReviewV1
    _join_type = CodingWindowsWorkerHistorySemanticJoinV1
    """One guarded reference set, with no history retirement authority."""

    _backup_observation_type = CodingWorkerBackupReferenceObservationV1


__all__ = [
    "CodingWindowsWorkerPackageReferenceReviewV1",
]


_restore_identity(
    CodingWindowsWorkerPackageReferenceReviewV1, __name__, "loushang.coding.package_product_worker_windows_package_references", set()
)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_package_references"
)
