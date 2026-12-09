"""Read Windows Worker recovery evidence under the existing Package Product guards."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal as Literal

from loushang.harness.package_product._backup_topology import (
    CodingWorkerBackupReferenceObservationV1,
)
from loushang.harness.package_product._coding_windows_worker_activation_state_journal import (
    CodingWindowsWorkerActivationStateJournal,
    open_coding_windows_product_worker_activation_state_store,
)
from loushang.harness.package_product._coding_windows_worker_launch_intent import (
    _INTENT_RECORDS,
    CodingWindowsWorkerLaunchIntentV1,
)
from loushang.harness.package_product._coding_windows_worker_payload_inventory import (
    CodingWindowsWorkerPayloadInventoryError,
    inspect_windows_worker_payload_stages,
)
from loushang.harness.package_product._coding_windows_worker_supervisor_journal import (
    CodingWindowsProductWorkerSupervisorJournal,
)
from loushang.harness.package_product._windows_worker_history import (
    ObserveWindowsWorkerBackup,
)
from loushang.harness.package_product._windows_worker_recovery import (
    CrashStageRetirementProfile,
    WindowsAttemptGcObservationFields,
    WindowsProductWorkerCleanupEvidence,
    WindowsProductWorkerCrashRecovery,
    WindowsProductWorkerHistoryJournals,
    WindowsWorkerRetirementProofs,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsProductWorkerPendingLaunchV1,
    CodingWindowsWorkerPayloadLeaseV1,
    CodingWindowsWorkerPayloadMaterializationError,
)
from loushang.harness.package_product._worker_windows_attempt import (
    WindowsProductWorkerPayload,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker._windows_provisioning_journal import (
    WindowsWorkerProvisioningAttemptV1,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._opt_in import CodingWorkerOptInDecisionV1
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptError,
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._windows_record_journals import (
    CodingWindowsWorkerOptInJournal,
    CodingWindowsWorkerReceiptJournal,
)
from loushang.harness.worker.history._windows_recovery import (
    WindowsRecoveryAdmission,
    WindowsRecoveryAttemptV1,
    WindowsWorkerAttemptReferenceFields,
    _WindowsOrphanRuntimeReviewMethods,
)
from loushang.harness.worker.history._windows_semantic_contracts import _RecoveryFacts
from loushang.harness.worker.journal import WorkerAttemptPhase as WorkerAttemptPhase


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerRecoveryAttemptV1(WindowsRecoveryAttemptV1):
    """Observed attempt facts; no member grants launch or cleanup authority."""


@compatibility_record
class CodingWindowsWorkerOfflineRecoverySnapshotV1(_RecoveryFacts):
    """One lease-quiescent, no-effect view for a later recovery decision.

    Retained histories and GC/backup observations are checkpoint inputs only.
    This view grants no receipt retirement, Package GC, or pruning authority.
    """

    attempts: tuple[CodingWindowsWorkerRecoveryAttemptV1, ...]
    opt_in_decisions: tuple[CodingWorkerOptInDecisionV1, ...]
    receipt_records: tuple[CodingWorkerReceiptRecordV1, ...]
    retained_activation_attempts: tuple[CodingProductWorkerRetainedAttemptV1, ...]
    worker_backup_observations: tuple[CodingWorkerBackupReferenceObservationV1, ...]
    launch_intents: tuple[CodingWindowsWorkerLaunchIntentV1, ...] = ()


@compatibility_record
class CodingWindowsWorkerAttemptReferenceV1(WindowsWorkerAttemptReferenceFields):
    """One retained launch intent joined to its exact Windows Product receipt.

    This is read-only evidence. It does not certify native cleanup or permit
    receipt retirement, backup expiry, Package GC, or history pruning.
    """


@compatibility_record
class CodingWindowsWorkerAttemptGcObservationV1(WindowsAttemptGcObservationFields):
    """One attempt reference joined to the current Package GC reservations.

    The reservation journal only names Package revisions. Even an empty match
    cannot prove that backup or other Product owners released this attempt.
    """

    attempt_reference: CodingWindowsWorkerAttemptReferenceV1
    worker_backup_references: CodingWorkerBackupReferenceObservationV1


class CodingWindowsWorkerRecoveryAdmissionError(WorkerOperationError):
    pass


@history_record
class CodingWindowsWorkerOrphanRuntimeReviewV1(_WindowsOrphanRuntimeReviewMethods):
    """Observed identities only; every writeback needs a fresh native proof."""

    attempt: CodingWindowsWorkerRecoveryAttemptV1 | None
    receipt_record: CodingWorkerReceiptRecordV1 | None
    native_job_absent: bool | None = None


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerLiveCleanupReviewV1:
    """One live-runtime read; no field grants cleanup or Package GC."""

    runtime: CodingWindowsWorkerOrphanRuntimeReviewV1
    native: WindowsWorkerProvisioningAttemptV1 | None
    activation: CodingProductWorkerRetainedAttemptV1 | None


class CodingWindowsWorkerCrashCleanupReviewError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerCrashCleanupReviewV1:
    """One time-bound observation; it grants no native cleanup authority."""

    orphan_review: CodingWindowsWorkerOrphanRuntimeReviewV1
    native_revision: int
    native_spec_fingerprint: str
    payload_directory_identity: tuple[int, int]


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerCrashLeaseRepairReviewV1:
    """Time-bound evidence; Package rechecks it before appending repair."""

    orphan_review: CodingWindowsWorkerOrphanRuntimeReviewV1
    native_revision: int
    native_spec_fingerprint: str
    payload_directory_identity: tuple[int, int]


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerCrashNativeSettlementV1:
    attempt_id: str
    native_revision: int
    spec_fingerprint: str


_RECOVERY_ADMISSION = WindowsRecoveryAdmission(
    CodingWindowsWorkerRecoveryAttemptV1,
    CodingWindowsWorkerRecoveryAdmissionError,
    "coding_worker_payload_recovery_required",
)


_CodingWindowsWorkerHistories = WindowsProductWorkerHistoryJournals[
    CodingWindowsWorkerRecoveryAttemptV1,
    CodingWindowsWorkerOfflineRecoverySnapshotV1,
    CodingWindowsWorkerAttemptReferenceV1,
    CodingWindowsWorkerAttemptGcObservationV1,
    CodingWindowsWorkerOrphanRuntimeReviewV1,
]


def bind_windows_worker_recovery_inventory(
    *,
    retirement_proofs: Callable[[], WindowsWorkerRetirementProofs],
    observe_backup: ObserveWindowsWorkerBackup,
) -> _CodingWindowsWorkerHistories:
    return WindowsProductWorkerHistoryJournals(
        opt_in=CodingWindowsWorkerOptInJournal,
        receipt=CodingWindowsWorkerReceiptJournal,
        activation=CodingWindowsWorkerActivationStateJournal,
        supervisor=CodingWindowsProductWorkerSupervisorJournal,
        retained_type=CodingProductWorkerRetainedAttemptV1,
        orphan_review_type=lambda: CodingWindowsWorkerOrphanRuntimeReviewV1,
        product_id="coding",
        admission=_RECOVERY_ADMISSION,
        snapshot_type=CodingWindowsWorkerOfflineRecoverySnapshotV1,
        reference_type=CodingWindowsWorkerAttemptReferenceV1,
        observation_type=CodingWindowsWorkerAttemptGcObservationV1,
        retirement_proofs=retirement_proofs,
        inspect_payload_stages=inspect_windows_worker_payload_stages,
        intent_records=_INTENT_RECORDS,
        observe_backup=observe_backup,
        error_prefix="coding_worker",
    )


_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerRecoveryAttemptV1,
    CodingWindowsWorkerOfflineRecoverySnapshotV1,
    CodingWindowsWorkerAttemptReferenceV1,
    CodingWindowsWorkerAttemptGcObservationV1,
    CodingWindowsWorkerRecoveryAdmissionError,
):
    _restore_identity(_value, __name__, "loushang.coding.package_product_worker_windows_recovery_inventory", _seen)

_restore_identity(
    CodingWindowsWorkerOrphanRuntimeReviewV1, __name__, "loushang.coding.package_product_worker_windows_orphan_review", _seen
)


for _crash_export, _legacy_module in (
    (CodingWindowsWorkerLiveCleanupReviewV1, "cleanup_evidence"),
    (CodingWindowsWorkerCrashCleanupReviewError, "crash_cleanup_review"),
    (CodingWindowsWorkerCrashCleanupReviewV1, "crash_cleanup_review"),
    (CodingWindowsWorkerCrashLeaseRepairReviewV1, "crash_lease_repair"),
    (CodingWindowsWorkerCrashNativeSettlementV1, "crash_native_settlement"),
):
    _restore_identity(
        _crash_export, __name__,
        f"loushang.coding.package_product_worker_windows_{_legacy_module}", _seen,
    )


def bind_coding_windows_worker_crash_recovery(
    *,
    evidence_type: type[WindowsProductWorkerCleanupEvidence],
    stage_retirement: CrashStageRetirementProfile,
) -> WindowsProductWorkerCrashRecovery:
    from ._coding_worker_windows_installed_backend import (
        CodingWindowsWorkerInstalledBackendV1,
    )

    return WindowsProductWorkerCrashRecovery(
        record_type=CodingWindowsWorkerCrashLeaseRepairReviewV1,
        cleanup_type=CodingWindowsWorkerCrashCleanupReviewV1,
        cleanup_error=CodingWindowsWorkerCrashCleanupReviewError,
        cleanup_error_prefix="coding_worker_crash_cleanup",
        read_backend=CodingWindowsWorkerInstalledBackendV1._read,
        settlement_type=CodingWindowsWorkerCrashNativeSettlementV1,
        evidence_type=evidence_type,
        state_store=open_coding_windows_product_worker_activation_state_store,
        stage_retirement=stage_retirement,
    )


_MAX_PAYLOAD_BYTES = 16 * 1024 * 1024
_MAX_RETAINED_ATTEMPTS = 1024


def _payload_limits() -> tuple[int, int]:
    return _MAX_PAYLOAD_BYTES, _MAX_RETAINED_ATTEMPTS


def bind_coding_windows_payload(
    *,
    receipt_owner_type: type[object],
    histories: _CodingWindowsWorkerHistories,
) -> WindowsProductWorkerPayload[
    CodingWindowsWorkerPayloadLeaseV1,
    CodingWindowsProductWorkerPendingLaunchV1,
    CodingWindowsWorkerRecoveryAttemptV1,
]:
    from ._coding_worker_windows_installed_backend import (
        CodingWindowsWorkerInstalledBackendError,
    )

    return WindowsProductWorkerPayload(
        receipt_owner_type=receipt_owner_type,
        lease_type=CodingWindowsWorkerPayloadLeaseV1,
        pending_type=CodingWindowsProductWorkerPendingLaunchV1,
        histories=histories,
        limits=_payload_limits,
        error_type=CodingWindowsWorkerPayloadMaterializationError,
        error_prefix="coding_worker_payload",
        stale_errors=(
            CodingWorkerReceiptError,
            CodingWindowsWorkerInstalledBackendError,
            CodingWindowsWorkerPayloadMaterializationError,
            CodingWindowsWorkerPayloadInventoryError,
        ),
        stale_message="Coding Windows Product Worker selection changed",
    )


require_coding_windows_worker_current_attempt = _RECOVERY_ADMISSION.require_current
require_coding_windows_worker_native_release_attempt = _RECOVERY_ADMISSION.require_native_release
require_coding_windows_worker_terminal_cleanup_attempt = _RECOVERY_ADMISSION.require_terminal_cleanup
