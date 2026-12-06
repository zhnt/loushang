"""Read-only Product evidence for one Linux Worker history-retention decision.

This inventory grants no journal deletion authority. The current Product
backup type authority attests that Worker backups are unsupported; GC still
lacks an attempt-level closure decision.
"""

from __future__ import annotations

from typing import Literal as Literal

from loushang.harness.package_product._linux_worker_history import (
    CodingWorkerAttemptReferenceV1,
    CodingWorkerHistoryRetentionReviewV1,
    HistoryProofBindings,
    bind_coding_posix_history_proofs,
    review_history,
)
from loushang.harness.package_product._worker_product_authority import (
    CodingWorkerProductOptInOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.records import (
    PluginPackageRevisionRefV1 as PluginPackageRevisionRefV1,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1 as CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1 as CodingWorkerOptInDecisionV1,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1 as CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._retention import (
    GroupStatus as _GatedGroupStatus,
)
from loushang.harness.worker.history._snapshot import (
    CodingWorkerHistoryStreamSnapshotV1 as CodingWorkerHistoryStreamSnapshotV1,
)
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1 as CodingWorkerStartGateRecordV1,
)
from loushang.harness.worker.journal import (
    WorkerAttemptRecordV1 as WorkerAttemptRecordV1,
)

from .product_backup_types import (
    CodingWorkerBackupReferenceObservationV1 as CodingWorkerBackupReferenceObservationV1,
)
from .product_backup_types import (
    observe_coding_worker_backup_references_under_gc_guard,
)

GatedGroupStatus = _GatedGroupStatus


def review_coding_product_worker_history_retention(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWorkerHistoryRetentionReviewV1:
    """Join fresh Product facts while runtime and GC owner locks are held."""
    return review_history(_history_proof_bindings(), product, attempt_id=attempt_id)


__all__ = [
    "CodingWorkerAttemptReferenceV1",
    "CodingWorkerHistoryRetentionReviewV1",
    "review_coding_product_worker_history_retention",
]


def _history_proof_bindings() -> HistoryProofBindings[
    CodingWorkerHistoryRetentionReviewV1
]:
    from .product_worker_receipt import CodingWorkerProductReceiptOwner

    return bind_coding_posix_history_proofs(
        receipts=CodingWorkerProductReceiptOwner._history_for_product,
        admitted_opt_in=CodingWorkerProductOptInOwner,
        backup_attestation=observe_coding_worker_backup_references_under_gc_guard,
    )
