"""Read-only Product preflight for a Linux Worker stranded before effect start."""

from __future__ import annotations

from loushang.harness.package_product._linux_worker_history import (
    CodingWorkerHistoryRetentionReviewV1,
    _history_proof_bindings,
)
from loushang.harness.package_product._linux_worker_recovery import (
    RecoveryBindings,
    bind_coding_posix_recovery,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerRegisteredOrphanReviewV1 as CodingWorkerRegisteredOrphanReviewV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerRegisteredRecoveryError as CodingWorkerRegisteredRecoveryError,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1 as CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1 as CodingWorkerStartGateRecordV1,
)
from loushang.harness.worker.journal import (
    WorkerAttemptRecordV1 as WorkerAttemptRecordV1,
)

from .product_worker_payload import _PAYLOAD_CUSTODY
from .product_worker_payload import (
    CodingWorkerPayloadDebtPlanV1 as CodingWorkerPayloadDebtPlanV1,
)

__all__ = [
    "CodingWorkerRegisteredOrphanReviewV1",
    "CodingWorkerRegisteredRecoveryError",
    "repair_coding_product_worker_registered_orphan",
    "recover_coding_product_worker_registered_no_effect",
    "review_coding_product_worker_registered_orphan",
]


def _recovery_bindings() -> RecoveryBindings[CodingWorkerHistoryRetentionReviewV1]:
    """Bind actual owner/DTO classes and product data; perform no IO."""
    return _REGISTERED_RECOVERY.bindings()


_REGISTERED_RECOVERY, _GATED_RECOVERY = bind_coding_posix_recovery(
    history=_history_proof_bindings, custody=_PAYLOAD_CUSTODY,
)

review_coding_product_worker_registered_orphan = _REGISTERED_RECOVERY.review
repair_coding_product_worker_registered_orphan = _REGISTERED_RECOVERY.repair_orphan
recover_coding_product_worker_registered_no_effect = _REGISTERED_RECOVERY.recover_no_effect

settle_coding_product_worker_crash_c5 = _REGISTERED_RECOVERY.settle_crash_c5
settle_coding_product_worker_registered_c5 = _REGISTERED_RECOVERY.settle_registered_c5
read_coding_product_worker_registered_payload_repair_intent = _REGISTERED_RECOVERY.read_payload_intent
repair_coding_product_worker_registered_payload_debt = _REGISTERED_RECOVERY.repair_payload
