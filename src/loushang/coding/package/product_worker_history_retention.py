"""Read-only Product evidence for one Linux Worker history-retention decision.

This inventory grants no journal deletion authority. The current Product
backup type authority attests that Worker backups are unsupported; GC still
lacks an attempt-level closure decision.
"""

from __future__ import annotations

from typing import Literal

from loushang.harness.package_product._linux_worker_history import (
    HistoryProofBindings,
    review_history,
)
from loushang.harness.package_product._posix_worker_journals import (
    CodingProductWorkerSupervisorJournal,
    CodingWorkerStartGateJournal,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.records import (
    PluginPackageRevisionRefV1 as PluginPackageRevisionRefV1,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._activation_store import (
    CodingProductWorkerActivationStateJournal,
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
)
from loushang.harness.worker.history._opt_in_store import CodingWorkerOptInJournal
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._retention import (
    GroupStatus as GatedGroupStatus,
)
from loushang.harness.worker.history._retention import (
    RetentionReviewMethods,
    _AttemptReferenceFields,
)
from loushang.harness.worker.history._snapshot import (
    CodingWorkerHistoryStreamSnapshotV1,
)
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1,
)
from loushang.harness.worker.journal import (
    WorkerAttemptRecordV1 as WorkerAttemptRecordV1,
)

from .product_backup_types import (
    CodingWorkerBackupReferenceObservationV1,
    observe_coding_worker_backup_references_under_gc_guard,
)
from .product_worker_opt_in_owner import CodingWorkerProductOptInOwner


@compatibility_record
class CodingWorkerAttemptReferenceV1(_AttemptReferenceFields):
    """One retained Linux gate intent joined to its exact Product receipt.

    The start-gate journal supplies a durable reference for the ordinary
    pending Host and the explicit operator query. C5 attempt state remains a
    separate authority. This projection grants no closure or pruning power.
    """

    native_platform: Literal["linux"]
    gate_revision: int
    gate_phase: Literal["intent", "bound"]


@compatibility_record
class CodingWorkerHistoryRetentionReviewV1(
    RetentionReviewMethods[CodingWorkerAttemptReferenceV1]
):
    gate_record: CodingWorkerStartGateRecordV1 | None
    receipt_record: CodingWorkerReceiptRecordV1 | None
    current_opt_in: CodingWorkerOptInDecisionV1 | None
    group_status: GatedGroupStatus
    history_stream_snapshots: tuple[CodingWorkerHistoryStreamSnapshotV1, ...]
    retained_activation_references: tuple[CodingProductWorkerRetainedAttemptV1, ...]
    worker_backup_references: CodingWorkerBackupReferenceObservationV1 | None

    _product_id = "coding"
    _reference_type = CodingWorkerAttemptReferenceV1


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
    """Bind actual existing owners and pure Product data without reading history."""
    from loushang.harness.package_product._coding_worker_installed_native import (
        _PRODUCT_NATIVE_RELEASE,
    )
    from loushang.harness.package_product._coding_worker_native_release import (
        CodingWorkerNativeReleaseError,
    )
    from loushang.harness.package_product._worker_payload_records import (
        _CODING_PAYLOAD_STORAGE,
        CodingWorkerRegisteredPayloadRepairError,
        CodingWorkerRegisteredPayloadRepairIntentV1,
    )

    from .product_worker_history_checkpoint import _checkpoint_commands
    from .product_worker_history_stream_snapshot import _SNAPSHOT_HISTORY
    from .product_worker_receipt import CodingWorkerProductReceiptOwner
    from .product_worker_start_gate_recovery import (
        CodingWorkerGatedRecoveryError,
        CodingWorkerGatedRecoveryReviewV1,
    )

    return HistoryProofBindings(
        product_id="coding",
        product_label="Coding",
        gates=CodingWorkerStartGateJournal,
        supervisor=CodingProductWorkerSupervisorJournal.open_current,
        receipts=CodingWorkerProductReceiptOwner._history_for_product,
        opt_in_type=CodingWorkerOptInJournal,
        admitted_opt_in=CodingWorkerProductOptInOwner,
        activation_type=CodingProductWorkerActivationStateJournal,
        snapshots=_SNAPSHOT_HISTORY,
        checkpoints=_checkpoint_commands,
        registered_intent_type=CodingWorkerRegisteredPayloadRepairIntentV1,
        registered_repair_error=CodingWorkerRegisteredPayloadRepairError,
        payload=_CODING_PAYLOAD_STORAGE,
        native_custody=_PRODUCT_NATIVE_RELEASE,
        native_error=CodingWorkerNativeReleaseError,
        gated_error=CodingWorkerGatedRecoveryError,
        gated_review=CodingWorkerGatedRecoveryReviewV1,
        review=CodingWorkerHistoryRetentionReviewV1,
        reference=CodingWorkerAttemptReferenceV1,
        backup_attestation=observe_coding_worker_backup_references_under_gc_guard,
    )
