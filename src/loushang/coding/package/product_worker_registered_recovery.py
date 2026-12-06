"""Read-only Product preflight for a Linux Worker stranded before effect start."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.harness.package_product._linux_worker_recovery import (
    PosixRegisteredWorkerRecovery,
    RecoveryBindings,
    bind_coding_registered_recovery,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerRegisteredOrphanReviewV1 as CodingWorkerRegisteredOrphanReviewV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerRegisteredRecoveryError as CodingWorkerRegisteredRecoveryError,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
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

from .product_worker_history_retention import CodingWorkerHistoryRetentionReviewV1
from .product_worker_payload import (
    CodingWorkerPayloadDebtPlanV1 as CodingWorkerPayloadDebtPlanV1,
)

if TYPE_CHECKING:
    from .product_worker_registered_payload_repair import (
        CodingWorkerRegisteredPayloadRepairIntentV1,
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
    from .product_worker_cleanup_evidence import (
        _AUTHORITY_FINGERPRINT,
        _AUTHORITY_ID,
        _HOST_DOMAIN,
    )
    from .product_worker_history_retention import _history_proof_bindings

    return bind_coding_registered_recovery(
        history=_history_proof_bindings(),
        evidence_authority_id=_AUTHORITY_ID,
        evidence_authority_fingerprint=_AUTHORITY_FINGERPRINT,
        host_domain=_HOST_DOMAIN,
    )


_REGISTERED_RECOVERY: PosixRegisteredWorkerRecovery[
    CodingWorkerRegisteredOrphanReviewV1,
    CodingProductWorkerRetainedAttemptV1,
    CodingWorkerRegisteredPayloadRepairIntentV1,
] = PosixRegisteredWorkerRecovery(bindings=_recovery_bindings)

review_coding_product_worker_registered_orphan = _REGISTERED_RECOVERY.review
repair_coding_product_worker_registered_orphan = _REGISTERED_RECOVERY.repair_orphan
recover_coding_product_worker_registered_no_effect = _REGISTERED_RECOVERY.recover_no_effect
