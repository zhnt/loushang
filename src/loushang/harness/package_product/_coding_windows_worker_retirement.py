"""Retain the Windows Coding stage review and retirement wire and operation bindings."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from typing import Generic, TypeVar, cast

from loushang.harness.package_product._coding_backup_topology import (
    observe_coding_worker_backup_references_under_gc_guard,
)
from loushang.harness.package_product._coding_windows_worker_launch_intent import (
    CodingWindowsWorkerLaunchIntentV1,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerCrashCleanupReviewError as CodingWindowsWorkerCrashCleanupReviewError,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerCrashCleanupReviewV1,
    CodingWindowsWorkerCrashLeaseRepairReviewV1,
    CodingWindowsWorkerCrashNativeSettlementV1,
    CodingWindowsWorkerLiveCleanupReviewV1,
    CodingWindowsWorkerRecoveryAttemptV1,
    _CodingWindowsWorkerHistories,
    bind_coding_windows_worker_crash_recovery,
    bind_windows_worker_recovery_inventory,
)
from loushang.harness.package_product._windows_worker_history import (
    ObserveWindowsWorkerBackup,
)
from loushang.harness.package_product._windows_worker_recovery import (
    WindowsProductWorkerCleanupEvidence,
    WindowsProductWorkerCrashRecovery,
    WindowsProductWorkerGcHistoryAuthority,
    WindowsProductWorkerHistoryJournals,
    WindowsProductWorkerStageReviews,
    WindowsWorkerRetirementProofs,
)
from loushang.harness.package_product._windows_worker_retirement import (
    WindowsProductWorkerCompleteStageRetirement,
    WindowsProductWorkerCrashStageRetirement,
    WindowsProductWorkerPartialStageRetirement,
    WindowsProductWorkerUnlaunchedStageRetirement,
)
from loushang.harness.package_product._worker_product_authority import (
    _WindowsWorkerProductReceiptAuthority,
    coding_worker_session_scope_id,
)
from loushang.harness.package_product._worker_windows_attempt import (
    WindowsProductWorkerProvisioningAccess,
    WindowsWorkerRetirementRecords,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io,
)
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochRuntimeLeaseV1,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._base_codec import bind_history_schema
from loushang.harness.worker.history._windows_recovery import (
    _WindowsStageRetirementReceiptMethods,
)
from loushang.harness.worker.history._windows_stage_review_wire import (
    _WindowsCompleteStageReviewMethods,
    _WindowsCrashStageReviewMethods,
    _WindowsPartialStageReviewMethods,
    _WindowsReservedStageReviewMethods,
)


class CodingWindowsWorkerStageReviewError(WorkerOperationError):
    pass


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerStageReviewV1(_WindowsCompleteStageReviewMethods):
    _fingerprint_domain = b"loushang.coding-windows-worker-stage-review/v1\x00"
    _record_error = CodingWindowsWorkerStageReviewError
    _record_error_code = "coding_worker_stage_review_record_invalid"


class CodingWindowsWorkerPartialStageReviewError(WorkerOperationError):
    pass


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerPartialStageReviewV1(_WindowsPartialStageReviewMethods):
    _fingerprint_domain = b"loushang.coding-windows-worker-partial-stage-review/v1\x00"
    _record_error = CodingWindowsWorkerPartialStageReviewError
    _record_error_code = "coding_worker_partial_stage_review_invalid"


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerCrashStageReviewV1(_WindowsCrashStageReviewMethods):
    _fingerprint_domain = b"loushang.coding-windows-worker-crash-stage-review/v1\x00"


class CodingWindowsWorkerStageRetirementError(WorkerOperationError):
    pass


class CodingWindowsWorkerPartialStageRetirementError(WorkerOperationError):
    pass


class CodingWindowsWorkerUnlaunchedRetirementError(WorkerOperationError):
    pass


class CodingWindowsWorkerReservedReviewError(WorkerOperationError):
    pass


class CodingWindowsWorkerReservedSettlementError(WorkerOperationError):
    pass


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerReservedNoEffectReviewV1(_WindowsReservedStageReviewMethods):
    _fingerprint_domain = b"loushang.coding-windows-worker-reserved-review/v1\x00"
    _attempt_type = CodingWindowsWorkerRecoveryAttemptV1
    _intent_type = CodingWindowsWorkerLaunchIntentV1
    _record_error = CodingWindowsWorkerReservedReviewError
    _record_error_code = "coding_worker_reserved_review_invalid"


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerStageRetirementReceiptV1(
    _WindowsStageRetirementReceiptMethods
):
    _wire_error_type = CodingWindowsWorkerStageRetirementError
    _wire_error_code = "coding_worker_stage_retirement_receipt_invalid"


def bind_stage_reviews(
    histories: WindowsProductWorkerHistoryJournals,
) -> WindowsProductWorkerStageReviews[CodingWindowsWorkerStageReviewV1]:
    return WindowsProductWorkerStageReviews(
        histories=histories,
        complete_type=CodingWindowsWorkerStageReviewV1,
        complete_error_prefix="coding_worker_stage_review",
    )


@dataclass(frozen=True, slots=True)
class _StageRetirement:
    complete: WindowsProductWorkerCompleteStageRetirement[
        CodingWindowsWorkerStageReviewV1, CodingWindowsWorkerStageRetirementReceiptV1
    ]
    partial: WindowsProductWorkerPartialStageRetirement[
        CodingWindowsWorkerPartialStageReviewV1, CodingWindowsWorkerStageRetirementReceiptV1
    ]
    crash: WindowsProductWorkerCrashStageRetirement[
        CodingWindowsWorkerCrashStageReviewV1, CodingWindowsWorkerStageRetirementReceiptV1
    ]
    unlaunched: WindowsProductWorkerUnlaunchedStageRetirement[
        _WindowsReservedStageReviewMethods, CodingWindowsWorkerStageRetirementReceiptV1
    ]

    def proofs(self) -> WindowsWorkerRetirementProofs:
        return WindowsWorkerRetirementProofs(
            partial=self.partial, crash=self.crash,
            unlaunched=self.unlaunched, complete=self.complete,
        )


def bind_stage_retirement(
    reviews: WindowsProductWorkerStageReviews[CodingWindowsWorkerStageReviewV1],
    reserved_type: type[_WindowsReservedStageReviewMethods],
) -> _StageRetirement:
    complete = WindowsProductWorkerCompleteStageRetirement(
        records=WindowsWorkerRetirementRecords(
            stem="worker-stage",
            review_type=CodingWindowsWorkerStageReviewV1,
            receipt_type=CodingWindowsWorkerStageRetirementReceiptV1,
            io=_receipt_io,
            error_type=CodingWindowsWorkerStageRetirementError,
            start_invalid="coding_worker_stage_retirement_start_invalid",
            root_intent_invalid="coding_worker_stage_retirement_root_intent_invalid",
            receipt_invalid="coding_worker_stage_retirement_receipt_invalid",
        ),
        reviews=reviews,
        error_prefix="coding_worker_stage_retirement",
        entry_product_id="coding",
        entry_required_message="Windows Worker stage retirement requires a Product review",
    )

    partial = complete.partial_stage(
        CodingWindowsWorkerPartialStageReviewV1,
        error_type=CodingWindowsWorkerPartialStageRetirementError,
        error_prefix="coding_worker_partial_retirement",
    )
    crash = complete.crash_stage(CodingWindowsWorkerCrashStageReviewV1)
    unlaunched = complete.unlaunched_stage(
        reserved_type,
        error_type=CodingWindowsWorkerUnlaunchedRetirementError,
        error_prefix="coding_worker_unlaunched_retirement",
    )

    return _StageRetirement(complete, partial, crash, unlaunched)


def bind_windows_worker_stage_recovery(
    *, observe_backup: ObserveWindowsWorkerBackup,
) -> tuple[
    _CodingWindowsWorkerHistories,
    WindowsProductWorkerStageReviews[CodingWindowsWorkerStageReviewV1],
    _StageRetirement,
]:
    """Bind retirement proofs to the same history and stage readers that issue them."""
    histories = bind_windows_worker_recovery_inventory(
        retirement_proofs=lambda: retirements.proofs(),
        observe_backup=observe_backup,
    )
    reviews = bind_stage_reviews(histories)
    retirements = bind_stage_retirement(reviews, CodingWindowsWorkerReservedNoEffectReviewV1)
    return histories, reviews, retirements


_HISTORY_INVENTORY, _STAGE_REVIEWS, _retirements = bind_windows_worker_stage_recovery(
    observe_backup=observe_coding_worker_backup_references_under_gc_guard,
)
_NORMAL_STAGE_RETIREMENT = _retirements.complete
_PARTIAL_STAGE = _retirements.partial
_CRASH_STAGE = _retirements.crash
_UNLAUNCHED_STAGE = _retirements.unlaunched
_retirement_proofs = _retirements.proofs

inspect_coding_windows_product_worker_recovery_inventory = _HISTORY_INVENTORY.inspect_inventory
inspect_coding_windows_product_worker_attempt_references = _HISTORY_INVENTORY.inspect_references
inspect_coding_windows_product_worker_attempt_gc_observations = (
    _HISTORY_INVENTORY.inspect_gc_observations
)
inspect_coding_windows_product_worker_offline_recovery = _HISTORY_INVENTORY.inspect_offline
retire_coding_windows_product_worker_complete_stage = _NORMAL_STAGE_RETIREMENT.retire


class CodingWindowsProductWorkerProvisioningStateStore(WindowsProductWorkerProvisioningAccess):
    """Bind one exact LPAC attempt to the original Product state root."""

    _session_scope_id = staticmethod(coding_worker_session_scope_id)
    _histories = _HISTORY_INVENTORY


_restore_identity(
    CodingWindowsProductWorkerProvisioningStateStore,
    __name__,
    "loushang.coding.package_product_worker_windows_provisioning",
    set(),
)


_ReceiptOwnerT = TypeVar("_ReceiptOwnerT", bound=_WindowsWorkerProductReceiptAuthority)


class _CodingWindowsWorkerCleanupEvidence(
    WindowsProductWorkerCleanupEvidence[_ReceiptOwnerT, CodingWindowsWorkerLiveCleanupReviewV1],
    Generic[_ReceiptOwnerT],
):
    _review_type = CodingWindowsWorkerLiveCleanupReviewV1
    authority_id = "coding.windows-worker.cleanup-evidence.v2"
    authority_fingerprint = sha256(
        b"loushang.coding.windows-worker.cleanup-evidence/v2"
    ).hexdigest()
    _cleanup_product_id = "coding"
    _cleanup_histories = _HISTORY_INVENTORY
    _host_domain = "coding-windows-store:"
    _runtime_domain = "coding-windows-runtime:"


def _recovery_program() -> WindowsProductWorkerCrashRecovery:
    return bind_coding_windows_worker_crash_recovery(
        evidence_type=_CodingWindowsWorkerCleanupEvidence, stage_retirement=_CRASH_STAGE,
    )


_RECOVER_CRASH = partial(
    WindowsProductWorkerCrashRecovery.open_and_recover,
    product_id="coding",
    open_program=_recovery_program,
    unavailable="Windows Worker crash recovery requires its Coding Product",
)



def recover_coding_windows_product_worker_crash_attempt(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingProductWorkerRetainedAttemptV1:
    """Resume each completed edge without granting authority from a stale review."""
    return cast(
        CodingProductWorkerRetainedAttemptV1,
        _RECOVER_CRASH(product, attempt_id=attempt_id),
    )


def review_coding_windows_product_worker_crash_cleanup(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerCrashCleanupReviewV1:
    """Join an orphan, exact stage and current LPAC spec without an effect."""
    return cast(
        "CodingWindowsWorkerCrashCleanupReviewV1",
        _recovery_program().review_cleanup(product, attempt_id=attempt_id),
    )


def review_coding_windows_product_worker_crash_lease_repair(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerCrashLeaseRepairReviewV1:
    """Observe an orphan with complete native and Supervisor settlement."""
    return cast(
        "CodingWindowsWorkerCrashLeaseRepairReviewV1",
        _recovery_program().review_lease(product, attempt_id=attempt_id),
    )


def repair_coding_windows_product_worker_crash_orphan_runtime(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    expected_review: CodingWindowsWorkerCrashLeaseRepairReviewV1,
) -> PackageEpochRuntimeLeaseV1:
    """Recheck settlement under Package→Product locks before lease repair."""
    return _recovery_program().repair_lease(product, expected_review=expected_review)


def settle_coding_windows_product_worker_crash_native(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    expected_review: CodingWindowsWorkerCrashCleanupReviewV1,
) -> CodingWindowsWorkerCrashNativeSettlementV1:
    """Recheck exact Product evidence under Package→GC locks before effects."""
    return cast(
        "CodingWindowsWorkerCrashNativeSettlementV1",
        _recovery_program().settle_native(product, expected_review=expected_review),
    )


def review_coding_windows_product_worker_partial_stage(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerPartialStageReviewV1:
    """Review a marker-absent stage under exclusive Package quiescence."""

    return _STAGE_REVIEWS.review_partial(
        product,
        attempt_id=attempt_id,
        record_type=CodingWindowsWorkerPartialStageReviewV1,
    )


def review_coding_windows_product_worker_reserved_no_effect(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerReservedNoEffectReviewV1:
    """Capture one exact Product stage while all Package runtimes are closed."""

    return _review_no_effect(product, attempt_id=attempt_id, settled=False)


def review_coding_windows_product_worker_settled_unlaunched(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerReservedNoEffectReviewV1:
    """Capture a settled reservation with no Supervisor or native effect."""

    return _review_no_effect(product, attempt_id=attempt_id, settled=True)


_review_no_effect = partial(
    _STAGE_REVIEWS.review_no_effect,
    record_type=CodingWindowsWorkerReservedNoEffectReviewV1,
)


class CodingWindowsWorkerGcHistoryAuthority(WindowsProductWorkerGcHistoryAuthority):
    """Require settled Worker history before Package root GC."""

    _journals = _HISTORY_INVENTORY
    _invalid_product = "Coding Windows Worker GC requires its Product owner"


# Restore the original SDK identities used by existing pickles.
for _legacy_module, _records in (
    ("reserved_review", (review_coding_windows_product_worker_reserved_no_effect, review_coding_windows_product_worker_settled_unlaunched,)),
    ("partial_stage_review", (review_coding_windows_product_worker_partial_stage,)),
    ("crash_native_settlement", (settle_coding_windows_product_worker_crash_native,)),
    ("crash_lease_repair", (review_coding_windows_product_worker_crash_lease_repair, repair_coding_windows_product_worker_crash_orphan_runtime,)),
    ("crash_cleanup_review", (review_coding_windows_product_worker_crash_cleanup,)),
    ("crash_recovery", (recover_coding_windows_product_worker_crash_attempt,)),
    ("stage_review", (CodingWindowsWorkerStageReviewError, CodingWindowsWorkerStageReviewV1)),
    (
        "partial_stage_review",
        (CodingWindowsWorkerPartialStageReviewError, CodingWindowsWorkerPartialStageReviewV1),
    ),
    ("crash_stage_review", (CodingWindowsWorkerCrashStageReviewV1,)),
    (
        "reserved_review",
        (
            CodingWindowsWorkerReservedNoEffectReviewV1,
            CodingWindowsWorkerReservedReviewError,
            CodingWindowsWorkerReservedSettlementError,
        ),
    ),
    (
        "stage_retirement",
        (
            CodingWindowsWorkerStageRetirementError,
            CodingWindowsWorkerPartialStageRetirementError,
            CodingWindowsWorkerUnlaunchedRetirementError,
            CodingWindowsWorkerStageRetirementReceiptV1,
        ),
    ),
):
    _legacy = f"loushang.coding.package_product_worker_windows_{_legacy_module}"
    _seen: set[int] = set()
    for _record in _records:
        _restore_identity(_record, __name__, _legacy, _seen)


_restore_identity(
    CodingWindowsWorkerGcHistoryAuthority, __name__,
    "loushang.coding.package_product_worker_windows_gc_history", set(),
)
