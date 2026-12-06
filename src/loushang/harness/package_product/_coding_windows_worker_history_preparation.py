"""Canonical Windows Worker history preparation, without cutover authority.

The record binds a complete guarded source inventory to one semantic read. It
cannot replace the original journals, permit a fresh attempt, or delete bytes.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_windows_worker_history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io as _receipt_io,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._base_codec import wire_history_record
from loushang.harness.worker.history._windows_checkpoint import (
    _WindowsHistoryPreparationMethods,
)
from loushang.harness.worker.history._windows_sources import (
    CodingWindowsWorkerHistorySourceSnapshotV1,
)


@wire_history_record
class CodingWindowsWorkerHistoryPreparationV1(_WindowsHistoryPreparationMethods):
    """A no-authority commitment to exact source and semantic identities."""

    _source_snapshot_type = CodingWindowsWorkerHistorySourceSnapshotV1
    _semantic_read_type = CodingWindowsWorkerHistorySemanticReadV1

    source_snapshot: CodingWindowsWorkerHistorySourceSnapshotV1


__all__ = [
    "CodingWindowsWorkerHistoryPreparationV1",
]


_restore_identity(
    CodingWindowsWorkerHistoryPreparationV1, __name__, "loushang.coding.package_product_worker_windows_history_preparation", set()
)
