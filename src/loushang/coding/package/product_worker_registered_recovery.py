"""Read-only Product preflight for a Linux Worker stranded before effect start."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from loushang.harness.package_product._linux_worker_recovery import (
    PosixRegisteredWorkerRecovery,
    RecoveryBindings,
)
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochRuntimeLeaseV1,
)
from loushang.harness.worker.history._retention import RegisteredOrphanReviewMethods
from loushang.harness.worker.journal import WorkerAttemptRecordV1

from .product_worker_activation_history import CodingProductWorkerRetainedAttemptV1
from .product_worker_history_retention import CodingWorkerHistoryRetentionReviewV1
from .product_worker_payload import CodingWorkerPayloadDebtPlanV1
from .product_worker_receipt import CodingWorkerReceiptRecordV1
from .product_worker_start_gate_journal import CodingWorkerStartGateRecordV1

if TYPE_CHECKING:
    from .product_worker_registered_payload_repair import (
        CodingWorkerRegisteredPayloadRepairIntentV1,
    )


class CodingWorkerRegisteredRecoveryError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingWorkerRegisteredOrphanReviewV1(RegisteredOrphanReviewMethods):
    _product_id = "coding"
    attempt_id: str
    gate_record: CodingWorkerStartGateRecordV1 | None
    activation_attempt: CodingProductWorkerRetainedAttemptV1 | None
    supervisor_attempt: WorkerAttemptRecordV1 | None
    receipt_record: CodingWorkerReceiptRecordV1 | None
    orphan_lease: PackageEpochRuntimeLeaseV1 | None
    payload_plan: CodingWorkerPayloadDebtPlanV1 | None
    host_identity: str
    current_boot_identity: str
    runtime_epoch: int
    store_root_identity: str
    unrecognized_worker_state_names: tuple[str, ...]
    repaired_orphan_lease: PackageEpochRuntimeLeaseV1 | None = None
    repaired_owner_revision: int | None = None


__all__ = [
    "CodingWorkerRegisteredOrphanReviewV1",
    "CodingWorkerRegisteredRecoveryError",
    "repair_coding_product_worker_registered_orphan",
    "recover_coding_product_worker_registered_no_effect",
    "review_coding_product_worker_registered_orphan",
]


def _recovery_bindings() -> RecoveryBindings[CodingWorkerHistoryRetentionReviewV1]:
    """Bind actual owner/DTO classes and product data; perform no IO."""
    from .product_worker_activation_state import CodingProductWorkerActivationStateStore
    from .product_worker_cleanup_evidence import (
        _AUTHORITY_FINGERPRINT,
        _AUTHORITY_ID,
        _HOST_DOMAIN,
    )
    from .product_worker_crash_c5_settlement import (
        CodingWorkerCrashC5SettlementError,
    )
    from .product_worker_history_retention import _history_proof_bindings
    from .product_worker_registered_c5_settlement import (
        CodingWorkerRegisteredC5SettlementError,
    )

    return RecoveryBindings(
        history=_history_proof_bindings(),
        registered_review=CodingWorkerRegisteredOrphanReviewV1,
        recovery_error=CodingWorkerRegisteredRecoveryError,
        registered_c5_error=CodingWorkerRegisteredC5SettlementError,
        crash_c5_error=CodingWorkerCrashC5SettlementError,
        evidence_authority_id=_AUTHORITY_ID,
        evidence_authority_fingerprint=_AUTHORITY_FINGERPRINT,
        state_store_type=CodingProductWorkerActivationStateStore,
        host_domain=_HOST_DOMAIN,
        cleanup_owner_message="Coding Worker cleanup requires its Linux Product owner",
    )


_REGISTERED_RECOVERY: PosixRegisteredWorkerRecovery[
    CodingWorkerRegisteredOrphanReviewV1,
    CodingProductWorkerRetainedAttemptV1,
    CodingWorkerRegisteredPayloadRepairIntentV1,
] = PosixRegisteredWorkerRecovery(bindings=_recovery_bindings)

review_coding_product_worker_registered_orphan = _REGISTERED_RECOVERY.review
repair_coding_product_worker_registered_orphan = _REGISTERED_RECOVERY.repair_orphan
recover_coding_product_worker_registered_no_effect = _REGISTERED_RECOVERY.recover_no_effect
