"""Read-only Product recovery review for one gated Linux Worker attempt.

The review correlates durable Product and Supervisor histories with the exact
installed native closure and a fresh Hosting group observation. It never
changes attempt state or grants payload-deletion authority.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_worker_native_release import (
    CodingWorkerNativeReleaseError as CodingWorkerNativeReleaseError,
)
from loushang.harness.package_product._linux_worker_recovery import (
    PosixWorkerGatedRecovery,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerPayloadDebtPlanV1,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._retention import GroupStatus as GatedGroupStatus
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1,
    GatedRecoveryReviewMethods,
    OrphanGatedRecoveryReviewMethods,
)

from .product_worker_history_retention import (
    _history_proof_bindings as _history_bindings,
)
from .product_worker_payload import _PAYLOAD_CUSTODY

_ABANDONED_FAILURE_CODE = "coding_worker_host_lost"


class CodingWorkerGatedRecoveryError(WorkerOperationError):
    pass


@history_record
class CodingWorkerGatedRecoveryReviewV1(GatedRecoveryReviewMethods):
    gate_record: CodingWorkerStartGateRecordV1 | None
    group_status: GatedGroupStatus


@history_record
class CodingWorkerOrphanRuntimeReviewV1(OrphanGatedRecoveryReviewMethods):
    """Pre-quiescence join for one crashed Product Worker runtime lease."""

    gated_review: CodingWorkerGatedRecoveryReviewV1
    receipt_record: CodingWorkerReceiptRecordV1 | None
    payload_plan: CodingWorkerPayloadDebtPlanV1 | None
    _product_id = "coding"


__all__ = [
    "CodingWorkerGatedRecoveryError",
    "CodingWorkerGatedRecoveryReviewV1",
    "CodingWorkerOrphanRuntimeReviewV1",
]


_GATED_RECOVERY: PosixWorkerGatedRecovery[
    object, CodingWorkerGatedRecoveryReviewV1, CodingWorkerOrphanRuntimeReviewV1
] = PosixWorkerGatedRecovery(
    history=_history_bindings,
    custody=_PAYLOAD_CUSTODY,
    gated_review_type=CodingWorkerGatedRecoveryReviewV1,
    orphan_type=CodingWorkerOrphanRuntimeReviewV1,
    payload_plan_type=CodingWorkerPayloadDebtPlanV1,
    error_type=CodingWorkerGatedRecoveryError,
    error_prefix="coding_worker",
    abandoned_failure_code=_ABANDONED_FAILURE_CODE,
    receipt_invalid_message="Coding Worker receipt fingerprint is invalid",
)
