"""Read-only Windows Worker history at the existing Package Product boundary.

The fixed programs borrow the original journal, inventory, backup-policy and
retirement owners. Journal bindings are lazy constructors of those same owners;
no source fields or transaction stages are supplied through callbacks, and no
read operation acquires repair or deletion authority.
"""

from __future__ import annotations

import os as os
from collections.abc import Callable, Iterator, Mapping
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from functools import partial
from typing import Generic, Protocol, Self, TypeVar, cast

from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner as WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.worker.authority.receipts import (
    ClosedProductWorkerCrashRecoveryAuthority,
    _WindowsWorkerProductReceiptAuthority,
)
from loushang.harness.package_product.worker.history.windows_proof import (
    WindowsProductWorkerHistoryJournals,
    _ActivationHistory,
    _FullReviewT,
    _PartialReviewT,
    _ReservedReviewT,
    _StageReviewT,
    find_windows_product_worker_attempt_under_guard,
)
from loushang.harness.package_product.worker.windows.attempt import (
    is_attempt_id,
    is_windows_product,
    require_windows_worker_retirement_entry,
    require_windows_worker_retirement_root,
    settle_windows_product_worker_native_cleanup,
    windows_product_worker_offline_read,
    windows_product_worker_offline_write,
)
from loushang.harness.package_product.worker.windows.stage import (
    CapturedWindowsWorkerStage,
    capture_windows_product_worker_partial_stage,
    capture_windows_product_worker_reserved_stage,
    captured_stage_review_fields,
)
from loushang.harness.package_product.worker.windows.stage import (
    capture_windows_product_worker_stage as capture_windows_product_worker_stage,
)
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochRuntimeLeaseV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_lease_registry import (
    PackageWindowsRuntimeQuiescenceV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
    open_windows_directory as open_windows_directory,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
    windows_stat_at as windows_stat_at,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.worker._native_profile_bridge import (
    _rebuild_windows_lpac_cleanup_spec as _rebuild_windows_lpac_cleanup_spec,
)
from loushang.harness.worker._windows_provisioning_journal import (
    WindowsWorkerProvisioningAttemptV1,
    WindowsWorkerProvisioningStateJournal,
)
from loushang.harness.worker._windows_provisioning_journal import (
    inspect_windows_worker_provisioning_attempts as inspect_windows_worker_provisioning_attempts,
)
from loushang.harness.worker.contracts import ManagedWorkerLaunchRequestV1
from loushang.harness.worker.history._activation import (
    _RetainedAttemptFields,
)
from loushang.harness.worker.history._receipts import (
    _ReceiptRecordMethods,
)
from loushang.harness.worker.history._windows_launch_intent_base import (
    WindowsLaunchIntentMethods,
)
from loushang.harness.worker.history._windows_product_journals import (
    settle_windows_crashed_supervisor_record,
)
from loushang.harness.worker.history._windows_recovery import (
    WindowsLiveCleanupReview,
    WindowsRecoveryAttemptV1,
    WindowsWorkerCleanupEvidence,
    _valid_crash_effect_history,
    _WindowsOrphanRuntimeReviewMethods,
)
from loushang.harness.worker.history._windows_recovery import (
    require_windows_worker_repair_record as _require_repair_record,
)
from loushang.harness.worker.history._windows_recovery import (
    windows_worker_crash_cleanup_history_matches as _crash_cleanup_history_matches,
)
from loushang.harness.worker.history._windows_recovery import (
    windows_worker_crash_settled_history_matches as _crash_settled_history_matches,
)
from loushang.harness.worker.history._windows_semantic_contracts import (
    launch_matches_intent,
    native_attempt_history_matches,
    native_attempt_identity_matches,
    native_attempts_for,
)
from loushang.harness.worker.history._windows_stage_review_wire import (
    _WindowsCompleteStageReviewMethods,
    _WindowsCrashStageReviewMethods,
    _WindowsReservedStageReviewMethods,
    windows_worker_reserved_settled_document,
)
from loushang.harness.worker.journal import WorkerAttemptRecordV1
from loushang.harness.worker.payload._windows_stage_io import (
    WINDOWS_PAYLOAD_STAGE_PREFIX,
    WindowsStageInspection,
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationCoordinator,
    ProductWorkerActivationReceiptV1,
    WorkerCleanupSettlementV2,
    _ActivationStateStore,
)
from loushang.hosting import (
    observe_windows_worker_job_absent as observe_windows_worker_job_absent,
)
from loushang.hosting.windows_backend_material import (
    WINDOWS_LPAC_PLATFORM_IMPORTS,
    WindowsBackendMaterialExpectationV1,
)


class ReadWindowsStageUnderGuard(Protocol[_StageReviewT]):
    def __call__(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        lease_owner_revision: int,
    ) -> _StageReviewT: ...


_PARTIAL_STAGE_DEBTS = (
    "payload_retained",
    "launch_intent_missing",
    "native_history_missing",
    "supervisor_history_missing",
)


_CrashReviewT = TypeVar("_CrashReviewT", bound=_WindowsCrashStageReviewMethods)


@dataclass(frozen=True, slots=True)
class WindowsProductWorkerStageReviews(Generic[_FullReviewT]):
    """Review the same retained stage through the Product's read-only history."""

    histories: WindowsProductWorkerHistoryJournals
    complete_type: type[_FullReviewT]
    complete_error_prefix: str

    @property
    def complete_settlement_unverified_code(self) -> str:
        return self.complete_error_prefix + "_settlement_unverified"

    def inspection(self) -> WindowsStageInspection:
        return WindowsStageInspection(
            self.histories.intent_records.record_type,
            self.complete_type._record_error,
            self.complete_error_prefix,
            self.complete_type._payload_maximum(),
        )

    def capture_complete(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        expected_stage: tuple[int, int],
        intent: WindowsLaunchIntentMethods,
    ) -> CapturedWindowsWorkerStage:
        return capture_windows_product_worker_stage(
            product, attempt_id=attempt_id, expected_stage=expected_stage,
            intent=intent, inspect=self.inspection,
        )

    def capture_partial(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        expected_stage: tuple[int, int] | None,
        lease_owner_revision: int,
        record_type: type[_PartialReviewT],
    ) -> _PartialReviewT:
        return capture_windows_product_worker_partial_stage(
            product, attempt_id=attempt_id, expected_stage=expected_stage,
            lease_owner_revision=lease_owner_revision, record_type=record_type,
            inspect=self.inspection, error_prefix=self.histories.error_prefix + "_partial_stage",
        )

    def capture_reserved(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        intent: WindowsLaunchIntentMethods,
        native_revision: int | None,
        lease_owner_revision: int,
        record_type: type[_ReservedReviewT],
    ) -> _ReservedReviewT:
        return capture_windows_product_worker_reserved_stage(
            product, intent=intent, native_revision=native_revision,
            lease_owner_revision=lease_owner_revision, record_type=record_type,
            inspection=self.inspection, error_prefix=self.histories.error_prefix + "_reserved",
        )

    def _review_offline(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        role: str,
        error_type: type[Exception],
        error_prefix: str,
        review: ReadWindowsStageUnderGuard[_StageReviewT],
    ) -> _StageReviewT:
        if not is_windows_product(
            product, self.histories.product_id, os.name
        ) or not is_attempt_id(attempt_id):
            raise OSError(f"Windows Worker {role} review requires a Product owner")
        with windows_product_worker_offline_read(
            product,
            active_message=error_prefix + "_runtime_active",
            active_error=error_type,
        ) as quiescence:
            return review(
                product,
                attempt_id=attempt_id,
                lease_owner_revision=quiescence.owner_revision,
            )

    def review_complete(
        self, product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _FullReviewT:
        return self._review_offline(
            product, attempt_id=attempt_id,
            role="stage", error_type=self.complete_type._record_error,
            error_prefix=self.complete_error_prefix, review=self.review_complete_under_guard,
        )

    def review_no_effect(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        settled: bool,
        record_type: type[_ReservedReviewT],
    ) -> _ReservedReviewT:
        role = "unlaunched" if settled else "reserved"

        review = partial(
            self.review_no_effect_under_guard,
            settled=settled,
            record_type=record_type,
        )

        return self._review_offline(
            product, attempt_id=attempt_id,
            role=role, error_type=record_type._record_error,
            error_prefix=f"{self.histories.error_prefix}_{role}", review=review,
        )

    def review_complete_under_guard(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        lease_owner_revision: int,
    ) -> _FullReviewT:
        product.assert_root_gc_authority_current()
        record_type = self.complete_type
        error_prefix = self.complete_error_prefix
        attempt = find_windows_product_worker_attempt_under_guard(self.histories, product, attempt_id)
        if attempt is None:
            raise record_type._record_error(error_prefix + "_attempt_unavailable")
        if (
            attempt.observed_debts != ("payload_retained", "launch_intent_retained")
            or attempt.native_phase != "settled"
            or attempt.supervisor_phase != "stopped"
            or attempt.native_revision is None
            or attempt.supervisor_revision is None
            or attempt.payload_directory_identity is None
        ):
            raise record_type._record_error(self.complete_settlement_unverified_code)
        intent = self.histories.intent_records.read_under_guard(product, attempt_id)
        if intent is None:
            raise record_type._record_error(error_prefix + "_intent_missing")
        captured = self.capture_complete(
            product,
            attempt_id=attempt_id,
            expected_stage=attempt.payload_directory_identity,
            intent=intent,
        )
        review = cast(Callable[..., _FullReviewT], record_type)(
            attempt_id=attempt_id,
            intent_fingerprint=intent.fingerprint,
            lease_owner_revision=lease_owner_revision,
            native_revision=attempt.native_revision,
            supervisor_revision=attempt.supervisor_revision,
            entrypoint=captured.entrypoint,
            **captured_stage_review_fields(captured),
        )
        product.assert_root_gc_authority_current()
        return review

    def review_partial(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        record_type: type[_PartialReviewT],
    ) -> _PartialReviewT:
        error_prefix = self.histories.error_prefix + "_partial_stage"

        def capture(
            product: WindowsLocalWheelProductSessionOwner,
            *,
            attempt_id: str,
            lease_owner_revision: int,
        ) -> _PartialReviewT:
            product.assert_root_gc_authority_current()
            attempt = find_windows_product_worker_attempt_under_guard(self.histories, product, attempt_id)
            if (
                attempt is None
                or attempt.observed_debts != _PARTIAL_STAGE_DEBTS
                or attempt_id in self.histories.inspect_retirements(product)
            ):
                raise record_type._record_error(error_prefix + "_history_unverified")
            review = self.capture_partial(
                product,
                attempt_id=attempt_id,
                expected_stage=attempt.payload_directory_identity,
                lease_owner_revision=lease_owner_revision,
                record_type=record_type,
            )
            product.assert_root_gc_authority_current()
            return review

        return self._review_offline(
            product,
            attempt_id=attempt_id,
            role="partial-stage",
            error_type=record_type._record_error,
            error_prefix=error_prefix,
            review=capture,
        )

    def review_no_effect_under_guard(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        lease_owner_revision: int,
        settled: bool,
        record_type: type[_ReservedReviewT],
    ) -> _ReservedReviewT:
        product.assert_root_gc_authority_current()
        role = "unlaunched" if settled else "reserved"
        history_error = f"{self.histories.error_prefix}_{role}_history_unverified"
        attempt = find_windows_product_worker_attempt_under_guard(self.histories, product, attempt_id)
        intent = self.histories.intent_records.read_under_guard(product, attempt_id)
        if (
            attempt is None
            or intent is None
            or attempt_id in self.histories.inspect_retirements(product)
        ):
            raise record_type._record_error(history_error)
        record_type._require_no_effect_candidate(
            attempt, intent, settled=settled, history_error=history_error
        )
        review = self.capture_reserved(
            product,
            intent=intent,
            native_revision=attempt.native_revision,
            lease_owner_revision=lease_owner_revision,
            record_type=record_type,
        )
        product.assert_root_gc_authority_current()
        return review

    def review_crash_under_guard(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        quiescence: PackageWindowsRuntimeQuiescenceV1,
        record_type: type[_CrashReviewT],
    ) -> _CrashReviewT:
        product.assert_root_gc_authority_current()
        joined = self.histories.capture_orphan_runtime(
            product, attempt_id=attempt_id, orphans=()
        )
        if not _crash_settled_history_matches(joined, repaired_lease=True):
            raise ValueError("Windows Worker crash stage history is unverified")
        attempt = joined.attempt
        receipt = joined.receipt_record
        assert attempt is not None and receipt is not None
        assert attempt.native_revision is not None
        assert attempt.payload_directory_identity is not None
        repair_record = _require_repair_record(
            quiescence, runtime_id=receipt.receipt.policy.product_runtime_id
        )
        intent = self.histories.intent_records.read_under_guard(product, attempt_id)
        if intent is None or not launch_matches_intent(attempt, intent):
            raise ValueError("Windows Worker crash stage launch intent changed")
        native = native_attempts_for(self.histories.inspect_native(product), attempt_id)
        identity = _require_crash_native_identity(
            native, attempt, receipt,
            phase="settled",
            request_fingerprint=intent.request_fingerprint,
            failure=ValueError,
            missing="Windows Worker crash stage native history is unverified",
            changed="Windows Worker crash stage native identity changed",
        )
        _rebuild_windows_lpac_cleanup_spec(
            identity=identity,
            runtime_root=product.state_root / (WINDOWS_PAYLOAD_STAGE_PREFIX + attempt_id),
            platform_imports=WINDOWS_LPAC_PLATFORM_IMPORTS,
            owner_private_ancestors=True,
        )
        captured = self.capture_complete(
            product,
            attempt_id=attempt_id,
            expected_stage=attempt.payload_directory_identity,
            intent=intent,
        )
        product.assert_root_gc_authority_current()
        return cast(Callable[..., _CrashReviewT], record_type)(
            attempt_id=attempt_id,
            intent_fingerprint=intent.fingerprint,
            lease_owner_revision=quiescence.owner_revision,
            repaired_lease_id=repair_record.lease.lease_id,
            lease_repair_revision=repair_record.record_revision,
            native_revision=attempt.native_revision,
            supervisor_revision=attempt.supervisor_revision,
            native_spec_fingerprint=cast(str, identity["specFingerprint"]),
            entrypoint=captured.entrypoint,
            **captured_stage_review_fields(captured),
        )


_CleanupReceiptOwnerT = TypeVar(
    "_CleanupReceiptOwnerT", bound=_WindowsWorkerProductReceiptAuthority
)
_LiveCleanupReviewT = TypeVar("_LiveCleanupReviewT", bound=WindowsLiveCleanupReview)


class WindowsProductWorkerCleanupEvidence(
    WindowsWorkerCleanupEvidence[_LiveCleanupReviewT],
    Generic[_CleanupReceiptOwnerT, _LiveCleanupReviewT],
):
    """Bind the existing read-only evidence owner to one Product component family.

    Normal, parent-enrollment and crash bindings keep the same authority and
    mutable instance state. Product identity domains and cleanup permission
    remain with the nominal Product subclass; no additional repair owner exists.
    """

    _product: WindowsLocalWheelProductSessionOwner
    _cleanup_product_id: str
    _cleanup_receipt_owner_type: type[_CleanupReceiptOwnerT]
    _cleanup_histories: WindowsProductWorkerHistoryJournals
    _host_domain: str
    _runtime_domain: str

    @classmethod
    def host_identity_for(cls, product: WindowsLocalWheelProductSessionOwner) -> str:
        return cls._host_domain + product.epoch_runtime.registry.store_id

    @classmethod
    def boot_identity_for(cls, receipt: ProductWorkerActivationReceiptV1) -> str:
        return cls._runtime_domain + receipt.policy.product_runtime_id

    @property
    def host_identity(self) -> str:
        return self.host_identity_for(self._product)

    @property
    def boot_identity(self) -> str:
        return self.boot_identity_for(self._receipt)

    def __init__(
        self,
        *,
        receipt_owner: _CleanupReceiptOwnerT,
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1,
    ) -> None:
        if (
            os.name != "nt"
            or type(receipt_owner) is not self._cleanup_receipt_owner_type
            or type(receipt) is not ProductWorkerActivationReceiptV1
            or type(request) is not ManagedWorkerLaunchRequestV1
            or request.identity.product_id != self._cleanup_product_id
            or request.identity.scope_id != receipt.policy.product_scope_id
            or request.identity.plugin_id != receipt.policy.plugin_id
            or request.identity.owner_generation
            != receipt.policy.owner_selection_generation
            or receipt_owner.product_owner.policy.product_id != self._cleanup_product_id
        ):
            raise ValueError("Windows C5 cleanup requires one bound Product attempt")
        receipt_owner.product_owner.assert_root_gc_authority_current()
        self._product: WindowsLocalWheelProductSessionOwner = (
            receipt_owner.product_owner
        )
        self._receipt = receipt
        self._attempt_id = request.identity.attempt_id
        self._owner_generation = request.identity.owner_generation
        self._request_fingerprint = request.fingerprint
        self._identity_fingerprint = request.identity.fingerprint
        self._mode = "normal"

    @classmethod
    def for_resume_parent_enrollment(
        cls,
        *,
        receipt_owner: _CleanupReceiptOwnerT,
        receipt: ProductWorkerActivationReceiptV1,
    ) -> Self:
        """Bind the stable evidence domain before any attempt materialization.

        This authority is used only to open C5 and enroll a Resume parent. It
        carries no attempt witness and therefore cannot settle an activation.
        """

        if (
            os.name != "nt"
            or type(receipt_owner) is not cls._cleanup_receipt_owner_type
            or type(receipt) is not ProductWorkerActivationReceiptV1
            or receipt_owner.product_owner.policy.product_id != cls._cleanup_product_id
            or receipt.policy.product_id != cls._cleanup_product_id
        ):
            raise ValueError("Windows C5 Resume enrollment requires one Product")
        receipt_owner.product_owner.assert_root_gc_authority_current()
        authority = cls.__new__(cls)
        authority._product = receipt_owner.product_owner
        authority._receipt = receipt
        authority._attempt_id = "resume-parent-enrollment"
        authority._owner_generation = receipt.policy.owner_selection_generation
        authority._request_fingerprint = "0" * 64
        authority._identity_fingerprint = "0" * 64
        authority._mode = "enrollment"
        return authority

    @classmethod
    def for_crash_recovery(
        cls,
        *,
        product: WindowsLocalWheelProductSessionOwner,
        receipt: ProductWorkerActivationReceiptV1,
        attempt_id: str,
    ) -> Self:
        """Bind a dead Session only from its persisted Product recovery join."""

        if (
            os.name != "nt"
            or type(product) is not WindowsLocalWheelProductSessionOwner
            or product.policy.product_id != cls._cleanup_product_id
            or type(receipt) is not ProductWorkerActivationReceiptV1
        ):
            raise ValueError("Windows C5 crash recovery requires an exact Product")
        return cls._from_crash_recovery(
            product=product,
            receipt=receipt,
            attempt_id=attempt_id,
            review_runtime=cls._cleanup_histories.review_orphan,
        )

    def current_tree_witness(self, *, attempt_id: str) -> _LiveCleanupReviewT:
        if attempt_id != self._attempt_id:
            raise ValueError("Windows C5 cleanup attempt changed")
        product = self._product
        registry = product.epoch_runtime.registry
        orphans = registry.review_orphans(store_id=registry.store_id)
        with product.gc_gate.guard():
            product.assert_root_gc_authority_current()
            runtime = self._cleanup_histories.capture_orphan_runtime(
                product, attempt_id=attempt_id, orphans=orphans
            )
            native = native_attempts_for(
                self._cleanup_histories.inspect_native(product), attempt_id
            )
            journal = self._cleanup_histories.activation(product)
            retained = tuple(
                item for item in journal.retained_attempts_read_only()
                if item.attempt_id == attempt_id
            )
            product.assert_root_gc_authority_current()
        return cast(Callable[..., _LiveCleanupReviewT], self._review_type)(
            runtime=runtime,
            native=native[0] if len(native) == 1 else None,
            activation=retained[0] if len(retained) == 1 else None,
        )


def _require_crash_native_identity(
    native: tuple[WindowsWorkerProvisioningAttemptV1, ...],
    attempt: WindowsRecoveryAttemptV1,
    receipt: _ReceiptRecordMethods,
    *,
    phase: str | None,
    request_fingerprint: str | None,
    failure: Callable[[str], Exception],
    missing: str,
    changed: str,
) -> Mapping[str, object]:
    """Join the observed native revision and request to the same retained receipt."""
    if len(native) != 1:
        raise failure(missing)
    [provisioned] = native
    identity = provisioned.identity
    if not native_attempt_history_matches(
        provisioned, attempt, phase=phase, revision=attempt.native_revision
    ) or not native_attempt_identity_matches(
        identity, attempt, receipt, request_fingerprint=request_fingerprint
    ):
        raise failure(changed)
    return identity


class WindowsCrashCleanupReview(Protocol):
    @property
    def orphan_review(self) -> _WindowsOrphanRuntimeReviewMethods: ...
    @property
    def native_revision(self) -> int: ...
    @property
    def native_spec_fingerprint(self) -> str: ...
    @property
    def payload_directory_identity(self) -> tuple[int, int]: ...


class WindowsWorkerBackendRelease(Protocol):
    @property
    def expectation(self) -> WindowsBackendMaterialExpectationV1: ...


class CrashStageRetirementProfile(Protocol):
    @property
    def reviews(self) -> WindowsProductWorkerStageReviews[_WindowsCompleteStageReviewMethods]: ...

    def retire_after_offline_review(
        self, product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> None: ...


def _retained_c5_attempt(
    journal: _ActivationHistory, attempt_id: str, *, missing: str
) -> _RetainedAttemptFields:
    retained = tuple(
        item for item in journal.retained_attempts_read_only() if item.attempt_id == attempt_id
    )
    if len(retained) != 1:
        raise ValueError(missing)
    return retained[0]


def _c5_attempt_document(
    attempts: Mapping[object, object], attempt_id: str
) -> Mapping[str, object] | None:
    matches = tuple(
        item for item in attempts.values()
        if isinstance(item, Mapping) and item.get("attemptId") == attempt_id
    )
    return matches[0] if len(matches) == 1 else None


@dataclass(frozen=True, slots=True)
class WindowsProductWorkerCrashRecovery:
    """Existing lease owner expanded to the complete fixed crash recovery command.

    Original history/native/C5 programs share their actual readers and journals;
    stage proof/deletion stays with the existing retirement owner. No action
    callbacks, cached roots, durable state or parallel recovery manager are added.
    """

    cleanup_type: Callable[..., WindowsCrashCleanupReview]
    cleanup_error: type[RuntimeError]
    cleanup_error_prefix: str
    read_backend: Callable[
        [WindowsLocalWheelProductSessionOwner], WindowsWorkerBackendRelease
    ]
    settlement_type: Callable[..., object]
    evidence_type: type[WindowsProductWorkerCleanupEvidence]
    state_store: Callable[[WindowsLocalWheelProductSessionOwner], _ActivationStateStore]
    stage_retirement: CrashStageRetirementProfile
    record_type: Callable[..., WindowsCrashCleanupReview]

    @property
    def histories(self) -> WindowsProductWorkerHistoryJournals:
        return self.stage_retirement.reviews.histories

    def _product_invalid(self, product: WindowsLocalWheelProductSessionOwner) -> bool:
        return not self.histories.accepts_product(product)

    @staticmethod
    def open_and_recover(
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        product_id: str,
        open_program: Callable[[], WindowsProductWorkerCrashRecovery],
        unavailable: str,
    ) -> _RetainedAttemptFields:
        """Reject a foreign owner before opening its recovery program."""
        if not is_windows_product(product, product_id, os.name):
            raise ValueError(unavailable)
        return open_program().recover(product, attempt_id=attempt_id)

    @contextmanager
    def guard_settled_review(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        orphans: tuple[PackageEpochRuntimeLeaseV1, ...],
    ) -> Iterator[WindowsCrashCleanupReview]:
        """Caller holds GC gate; pin retained stage across an optional Package append."""
        review = self.histories.capture_orphan_runtime(
            product, attempt_id=attempt_id, orphans=orphans
        )
        if not _crash_settled_history_matches(review):
            raise ValueError("Windows Worker crash settlement history is unverified")
        attempt = review.attempt
        receipt = review.receipt_record
        assert attempt is not None and receipt is not None
        assert attempt.native_revision is not None
        assert attempt.payload_directory_identity is not None
        native = native_attempts_for(
            self.histories.inspect_native(product), attempt_id
        )
        identity = _require_crash_native_identity(
            native, attempt, receipt,
            phase="settled",
            request_fingerprint=attempt.launch_request_fingerprint,
            failure=ValueError,
            missing="Windows Worker native settlement identity is unverified",
            changed="Windows Worker native settlement identity changed",
        )
        stage_name = WINDOWS_PAYLOAD_STAGE_PREFIX + attempt_id
        with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            stage = open_windows_directory(
                stage_name,
                dir_fd=root,
                share_delete=False,
                writable=False,
                read_control=True,
            )
            try:
                observed = os.fstat(stage)
                visible = windows_stat_at(root, stage_name)
                if (
                    observed.st_dev,
                    observed.st_ino,
                ) != attempt.payload_directory_identity or not os.path.samestat(
                    observed, visible
                ):
                    raise ValueError("Windows Worker crash payload stage changed")
                _rebuild_windows_lpac_cleanup_spec(
                    identity=identity,
                    runtime_root=product.state_root / stage_name,
                    platform_imports=WINDOWS_LPAC_PLATFORM_IMPORTS,
                    owner_private_ancestors=True,
                )
                if (
                    observe_windows_worker_job_absent(
                        cast(str, identity["jobObjectName"])
                    )
                    is not True
                ):
                    raise ValueError("Windows Worker crash Job is still present")
                product.assert_root_gc_authority_current()
                yield self.record_type(
                    orphan_review=review,
                    native_revision=attempt.native_revision,
                    native_spec_fingerprint=cast(str, identity["specFingerprint"]),
                    payload_directory_identity=attempt.payload_directory_identity,
                )
                product.assert_root_gc_authority_current()
            finally:
                os.close(stage)

    def review_lease(
        self, product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> WindowsCrashCleanupReview:
        if self._product_invalid(product) or not is_attempt_id(attempt_id):
            raise ValueError("Windows Worker crash lease review requires exact Product")
        registry = product.epoch_runtime.registry
        orphans = registry.review_orphans(store_id=registry.store_id)
        with product.gc_gate.read_guard():
            with self.guard_settled_review(
                product, attempt_id=attempt_id, orphans=orphans
            ) as review:
                return review

    def repair_lease(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        expected_review: WindowsCrashCleanupReview,
    ) -> PackageEpochRuntimeLeaseV1:
        if (
            self._product_invalid(product)
            or type(expected_review) is not self.record_type
            or len(expected_review.orphan_review.orphan_leases) != 1
        ):
            raise ValueError(
                "Windows Worker crash lease repair requires exact Product proof"
            )
        [expected_lease] = expected_review.orphan_review.orphan_leases
        registry = product.epoch_runtime.registry

        @contextmanager
        def validate_while_locked(lease: PackageEpochRuntimeLeaseV1) -> Iterator[None]:
            if lease != expected_lease:
                raise ValueError("Windows Worker crash orphan lease changed")
            with product.gc_gate.guard(require_write=True):
                with self.guard_settled_review(
                    product,
                    attempt_id=expected_review.orphan_review.attempt_id,
                    orphans=(lease,),
                ) as current:
                    if current != expected_review:
                        raise ValueError("Windows Worker crash lease review is stale")
                    yield

        registry.repair_orphan(
            expected_lease.lease_id, validation_guard=validate_while_locked
        )
        return expected_lease

    def review_cleanup(
        self, product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> WindowsCrashCleanupReview:
        if self._product_invalid(product) or not is_attempt_id(attempt_id):
            raise ValueError("Windows Worker crash cleanup review requires a Product")
        registry = product.epoch_runtime.registry
        orphans = registry.review_orphans(store_id=registry.store_id)
        with product.gc_gate.read_guard():
            review = self.histories.capture_orphan_runtime(
                product, attempt_id=attempt_id, orphans=orphans
            )
            attempt = review.attempt
            receipt = review.receipt_record
            if not _crash_cleanup_history_matches(review):
                raise self.cleanup_error(
                    self.cleanup_error_prefix + "_history_unverified"
                )
            assert attempt is not None and receipt is not None
            assert attempt.native_revision is not None
            assert attempt.payload_directory_identity is not None
            native = native_attempts_for(
                self.histories.inspect_native(product), attempt_id
            )
            identity = _require_crash_native_identity(
                native, attempt, receipt,
                phase=attempt.native_phase,
                request_fingerprint=attempt.launch_request_fingerprint,
                failure=self.cleanup_error,
                missing=self.cleanup_error_prefix + "_native_identity_unverified",
                changed=self.cleanup_error_prefix + "_native_identity_unverified",
            )
            stage = product.state_root / (WINDOWS_PAYLOAD_STAGE_PREFIX + attempt_id)
            _rebuild_windows_lpac_cleanup_spec(
                identity=identity,
                runtime_root=stage,
                platform_imports=WINDOWS_LPAC_PLATFORM_IMPORTS,
                owner_private_ancestors=True,
            )
            product.assert_root_gc_authority_current()
            if (
                observe_windows_worker_job_absent(cast(str, identity["jobObjectName"]))
                is not True
            ):
                raise self.cleanup_error(self.cleanup_error_prefix + "_job_unverified")
            current = find_windows_product_worker_attempt_under_guard(
                self.histories, product, attempt_id
            )
            if current != attempt:
                raise self.cleanup_error(self.cleanup_error_prefix + "_history_changed")
            current_native = native_attempts_for(
                self.histories.inspect_native(product), attempt_id
            )
            if current_native != native:
                raise self.cleanup_error(self.cleanup_error_prefix + "_history_changed")
            product.assert_root_gc_authority_current()
            return self.cleanup_type(
                orphan_review=review,
                native_revision=attempt.native_revision,
                native_spec_fingerprint=cast(str, identity["specFingerprint"]),
                payload_directory_identity=attempt.payload_directory_identity,
            )

    def _hold_cleanup_review(
        self,
        custody: ExitStack,
        product: WindowsLocalWheelProductSessionOwner,
        expected_review: WindowsCrashCleanupReview,
        *,
        invalid: str,
        lease_changed: str,
        stale: str,
    ) -> tuple[_WindowsOrphanRuntimeReviewMethods, str]:
        """Keep the reviewed orphan current under Package then Product custody."""
        if (
            self._product_invalid(product)
            or type(expected_review) is not self.cleanup_type
            or len(expected_review.orphan_review.orphan_leases) != 1
        ):
            raise ValueError(invalid)
        expected_orphan = expected_review.orphan_review
        [expected_lease] = expected_orphan.orphan_leases
        attempt_id = expected_orphan.attempt_id
        registry = product.epoch_runtime.registry
        lease = custody.enter_context(
            registry.guard_orphan_recovery(
                store_id=registry.store_id, lease_id=expected_lease.lease_id
            )
        )
        if lease != expected_lease:
            raise ValueError(lease_changed)
        custody.enter_context(product.gc_gate.guard(require_write=True))
        current = self.histories.capture_orphan_runtime(product, attempt_id=attempt_id, orphans=(lease,))
        if current != expected_orphan or not _crash_cleanup_history_matches(current):
            raise ValueError(stale)
        return current, attempt_id

    def settle_supervisor(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        expected_review: WindowsCrashCleanupReview,
    ) -> WorkerAttemptRecordV1 | None:
        with ExitStack() as custody:
            current, attempt_id = self._hold_cleanup_review(
                custody, product, expected_review,
                invalid="Windows Worker crash Supervisor requires exact Product proof",
                lease_changed="Windows Worker crash Supervisor lease changed",
                stale="Windows Worker crash Supervisor review is stale",
            )
            attempt = current.attempt
            assert attempt is not None
            assert attempt.native_job_name is not None
            intent = self.histories.intent_records.read_under_guard(product, attempt_id)
            if (
                intent is None
                or intent.identity_fingerprint
                != attempt.launch_identity_fingerprint
                or intent.stage_identity != attempt.payload_directory_identity
                or (attempt.native_revision != expected_review.native_revision)
                or (
                    attempt.payload_directory_identity
                    != expected_review.payload_directory_identity
                )
            ):
                raise ValueError("Windows Worker crash Supervisor identity changed")
            if (
                observe_windows_worker_job_absent(attempt.native_job_name)
                is not True
            ):
                raise ValueError("Windows Worker crash Job is still present")
            if attempt.supervisor_phase is None:
                product.assert_root_gc_authority_current()
                return None
            journal = self.histories.supervisor(product)
            records = tuple(
                (
                    item
                    for item in journal.inspect_records()
                    if item.attempt_id == attempt_id
                )
            )
            if not records:
                raise ValueError(
                    "Windows Worker crash Supervisor history disappeared"
                )
            record = records[-1]
            if (
                record.phase != attempt.supervisor_phase
                or record.record_revision != attempt.supervisor_revision
                or record.identity_fingerprint != intent.identity_fingerprint
                or (record.supervisor_epoch != intent.supervisor_epoch)
            ):
                raise ValueError("Windows Worker crash Supervisor history changed")
            settled = settle_windows_crashed_supervisor_record(journal, record)
            refreshed = find_windows_product_worker_attempt_under_guard(
                self.histories, product, attempt_id
            )
            if (
                refreshed is None
                or refreshed.native_revision != attempt.native_revision
                or refreshed.payload_directory_identity
                != attempt.payload_directory_identity
                or (
                    refreshed.launch_identity_fingerprint
                    != attempt.launch_identity_fingerprint
                )
                or (refreshed.supervisor_phase != settled.phase)
                or (refreshed.supervisor_revision != settled.record_revision)
                or (refreshed.supervisor_process_settled is not True)
                or (
                    observe_windows_worker_job_absent(attempt.native_job_name)
                    is not True
                )
            ):
                raise ValueError(
                    "Windows Worker crash Supervisor settlement changed"
                )
            product.assert_root_gc_authority_current()
            return settled

    def settle_native(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        expected_review: WindowsCrashCleanupReview,
    ) -> object:
        with ExitStack() as custody:
            current, attempt_id = self._hold_cleanup_review(
                custody, product, expected_review,
                invalid="Windows Worker crash settlement requires exact Product proof",
                lease_changed="Windows Worker crash lease changed",
                stale="Windows Worker crash cleanup review is stale",
            )
            attempt = current.attempt
            assert attempt is not None and current.receipt_record is not None
            if (
                attempt.supervisor_phase is not None
                and attempt.supervisor_process_settled is not True
            ):
                raise ValueError("Windows Worker crash Supervisor is unsettled")
            native = native_attempts_for(
                self.histories.inspect_native(product), attempt_id
            )
            if len(native) != 1:
                raise ValueError("Windows Worker native cleanup history changed")
            [provisioned] = native
            identity = provisioned.identity
            if (
                not native_attempt_history_matches(
                    provisioned,
                    attempt,
                    phase=attempt.native_phase,
                    revision=expected_review.native_revision,
                )
                or identity["specFingerprint"]
                != expected_review.native_spec_fingerprint
                or attempt.payload_directory_identity
                != expected_review.payload_directory_identity
                or not native_attempt_identity_matches(
                    identity,
                    attempt,
                    current.receipt_record,
                    request_fingerprint=attempt.launch_request_fingerprint,
                )
            ):
                raise ValueError("Windows Worker native cleanup identity changed")
            stage_name = WINDOWS_PAYLOAD_STAGE_PREFIX + attempt_id
            material = self.read_backend(product)
            return settle_windows_product_worker_native_cleanup(
                product,
                stage_name=stage_name,
                attempt_id=attempt_id,
                identity=identity,
                expected_stage_identity=expected_review.payload_directory_identity,
                material_expectation=material.expectation,
                settlement_type=self.settlement_type,
            )

    def settle_c5(
        self, product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _RetainedAttemptFields:
        if self._product_invalid(product):
            raise ValueError(
                f"Windows crash C5 settlement requires its {self.histories.product_id.capitalize()} Product"
            )
        runtime = self.histories.review_orphan(product, attempt_id=attempt_id)
        attempt = runtime.attempt
        record = runtime.receipt_record
        if (
            attempt is None
            or record is None
            or runtime.orphan_leases
            or (runtime.native_job_absent is not True)
            or (attempt.supervisor_phase != "process_settled")
            or (attempt.supervisor_process_settled is not True)
            or (attempt.native_phase != "settled")
            or (not _valid_crash_effect_history(attempt, settled=True))
            or (attempt.payload_directory_identity is not None)
            or (attempt.observed_debts != ("payload_missing", "launch_intent_retained"))
            or (attempt.launch_receipt_fingerprint != record.receipt.fingerprint)
        ):
            raise ValueError("Windows crash C5 Product recovery is incomplete")
        receipt = record.receipt
        journal = self.histories.activation(product)
        c5 = _retained_c5_attempt(
            journal, attempt_id, missing="Windows crash C5 attempt is missing or ambiguous"
        )
        if (
            not c5._matches_receipt(receipt, cleanup_contract_version=2)
            or (not c5.current)
        ):
            raise ValueError("Windows crash C5 attempt cannot be recovered")
        evidence = self.evidence_type.for_crash_recovery(
            product=product, receipt=receipt, attempt_id=attempt_id
        )
        if (
            c5.host_identity != evidence.host_identity
            or c5.boot_identity != evidence.boot_identity
        ):
            raise ValueError("Windows crash C5 owner identity changed")
        state = journal.load()
        attempts = None if state is None else state.get("attempts")
        if not isinstance(attempts, Mapping):
            raise ValueError("Windows crash C5 owner state is unavailable")
        exact = _c5_attempt_document(attempts, attempt_id)
        if (
            exact is None
            or exact.get("evidenceAuthorityId") != evidence.authority_id
            or exact.get("evidenceAuthorityFingerprint")
            != evidence.authority_fingerprint
            or exact.get("phase") != c5.phase
        ):
            raise ValueError("Windows crash C5 evidence authority changed")
        if c5.phase == "settled":
            if exact.get("cleanupSettlement") is None:
                raise ValueError("Windows crash C5 settlement record is missing")
            return c5
        coordinator = ProductWorkerActivationCoordinator(
            authority=_ClosedWindowsCrashRecoveryAuthority(product),
            evidence_authority=evidence,
            trusted_evidence_authority_id=evidence.authority_id,
            trusted_evidence_authority_fingerprint=evidence.authority_fingerprint,
            state_store=self.state_store(product),
        )
        generation = receipt.policy.owner_selection_generation
        coordinator.retire_exact(
            receipt=receipt, attempt_id=attempt_id, owner_generation=generation
        )
        coordinator.record_protocol_terminal(
            receipt=receipt, attempt_id=attempt_id, owner_generation=generation
        )
        tree = evidence.current_tree_witness(attempt_id=attempt_id)
        coordinator.record_cleanup_settlement(
            WorkerCleanupSettlementV2(
                receipt_fingerprint=receipt.fingerprint,
                attempt_id=attempt_id,
                owner_generation=generation,
                host_identity=evidence.host_identity,
                boot_identity=evidence.boot_identity,
                protocol_terminal=True,
                domain_retired=True,
                tree_settled=True,
                native_containment_settled=True,
            ),
            witness=tree,
            native_containment_witness=evidence.current_native_witness(),
        )
        [settled] = (
            item
            for item in journal.retained_attempts_read_only()
            if item.attempt_id == attempt_id
        )
        if settled.phase != "settled":
            raise ValueError("Windows crash C5 settlement did not persist")
        return settled

    def recover(
        self, product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _RetainedAttemptFields:
        current = self.histories.review_orphan(product, attempt_id=attempt_id)
        attempt = current.attempt
        record = current.receipt_record
        if attempt is None or record is None:
            raise ValueError("Windows Worker crash attempt is absent")
        journal = self.histories.activation(product)
        c5 = _retained_c5_attempt(
            journal, attempt_id, missing="Windows Worker crash C5 owner is missing or ambiguous"
        )
        receipt = record.receipt
        authority = self.evidence_type
        expected_host = authority.host_identity_for(product)
        expected_boot = authority.boot_identity_for(receipt)
        state = journal.load()
        attempts = None if state is None else state.get("attempts")
        exact = (
            _c5_attempt_document(attempts, attempt_id)
            if isinstance(attempts, Mapping)
            else None
        )
        if (
            not c5.current
            or c5.phase
            not in {"effect_started", "published", "cleanup_debt", "retired", "settled"}
            or not c5._matches_receipt(receipt, cleanup_contract_version=2)
            or (c5.host_identity != expected_host)
            or (c5.boot_identity != expected_boot)
            or exact is None
            or exact.get("evidenceAuthorityId") != authority.authority_id
            or exact.get("evidenceAuthorityFingerprint") != authority.authority_fingerprint
        ):
            raise ValueError("Windows Worker crash C5 owner changed")
        if attempt.supervisor_phase != "process_settled":
            review = self.review_cleanup(product, attempt_id=attempt_id)
            self.settle_supervisor(product, expected_review=review)
        current = self.histories.review_orphan(product, attempt_id=attempt_id)
        attempt = current.attempt
        if attempt is None:
            raise ValueError("Windows Worker crash attempt disappeared")
        if attempt.native_phase != "settled":
            review = self.review_cleanup(product, attempt_id=attempt_id)
            self.settle_native(product, expected_review=review)
        current = self.histories.review_orphan(product, attempt_id=attempt_id)
        if len(current.orphan_leases) == 1:
            lease_review = self.review_lease(product, attempt_id=attempt_id)
            self.repair_lease(product, expected_review=lease_review)
        elif current.orphan_leases:
            raise ValueError("Windows Worker crash orphan lease is ambiguous")
        current = self.histories.review_orphan(product, attempt_id=attempt_id)
        attempt = current.attempt
        if attempt is None:
            raise ValueError("Windows Worker crash attempt disappeared")
        if attempt.payload_directory_identity is not None:
            self.stage_retirement.retire_after_offline_review(product, attempt_id=attempt_id)
        return self.settle_c5(product, attempt_id=attempt_id)


WindowsCrashRecoveryCommand = Callable[..., _RetainedAttemptFields]

class _ClosedWindowsCrashRecoveryAuthority(
    ClosedProductWorkerCrashRecoveryAuthority[WindowsLocalWheelProductSessionOwner]
):
    _admission_error = "Windows crash recovery cannot change Worker admission"


def settle_windows_product_worker_reserved_no_effect(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    expected_review: _WindowsReservedStageReviewMethods,
    review_type: type[_WindowsReservedStageReviewMethods],
    reviews: WindowsProductWorkerStageReviews[_WindowsCompleteStageReviewMethods],
    error_type: type[RuntimeError],
    error_prefix: str,
) -> None:
    require_windows_worker_retirement_entry(
        product,
        expected_review,
        product_id=reviews.histories.product_id,
        review_type=review_type,
        message="Windows Worker reserved settlement requires a Product review",
    )
    history_error = error_prefix + "_history_changed"
    with windows_product_worker_offline_write(
        product,
        active_error=error_type,
        active_message=error_prefix + "_runtime_active",
    ) as quiescence:
        current_review = reviews.review_no_effect_under_guard(
            product,
            attempt_id=expected_review.attempt_id,
            lease_owner_revision=quiescence.owner_revision,
            settled=False,
            record_type=review_type,
        )
        if current_review != expected_review:
            raise error_type(error_prefix + "_review_stale")
        intent = reviews.histories.intent_records.read_under_guard(product, expected_review.attempt_id)
        if intent is None or intent.fingerprint != expected_review.intent_fingerprint:
            raise error_type(error_prefix + "_intent_changed")
        with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            require_windows_worker_retirement_root(
                product, root, reviews.inspection, error_type, error_prefix + "_root_changed"
            )
            attempts = inspect_windows_worker_provisioning_attempts(
                product.state_root, directory_fd=root
            )
            matches = native_attempts_for(attempts, expected_review.attempt_id)
            if (
                len(matches) != 1
                or matches[0].phase != "reserved"
                or matches[0].state_revision != 1
                or (
                    matches[0].identity["workerRequestFingerprint"]
                    != intent.request_fingerprint
                )
                or (
                    matches[0].identity["receiptFingerprint"]
                    != intent.receipt_fingerprint
                )
            ):
                raise error_type(history_error)
            journal = WindowsWorkerProvisioningStateJournal(
                product.state_root
                / f"worker-native-provisioning-{expected_review.attempt_id}.jsonl",
                identity=matches[0].identity,
            )
            current = journal.load(directory_fd=root)
            if current is None:
                raise error_type(history_error)
            settled = windows_worker_reserved_settled_document(
                current,
                expected_review=expected_review,
                error_type=error_type,
                history_error=history_error,
            )
            if not journal.compare_and_swap(
                expected_revision=1, document=settled, directory_fd=root
            ):
                raise error_type(history_error)
        product.assert_root_gc_authority_current()


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._windows_worker_recovery"
)
