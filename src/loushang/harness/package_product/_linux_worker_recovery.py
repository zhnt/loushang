"""Offline Linux Worker recovery over the existing Product and Worker owners.

Lease repair, payload repair and C5 CAS remain independent durable operations.
Bindings contain product values, actual DTO/errors and original owner types;
all evidence reads and mutations execute here, never through Code IO callbacks.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, replace
from hashlib import sha256
from typing import TYPE_CHECKING, ClassVar, Generic, Literal, NamedTuple, TypeVar, cast

import loushang.harness.worker.payload._recovery as _recovery
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    hold_offline_product_gc_guard,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationSnapshotV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochRuntimeLeaseV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.lease_registry import (
    PackageEpochRuntimeLeaseRegistry,
    PackageEpochRuntimeQuiescenceV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.contracts import ManagedWorkerLaunchRequestV1
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
    _RetainedAttemptFields,
)
from loushang.harness.worker.history._activation_store import SegmentedActivationJournal
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._no_effect import is_no_effect_closure
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1,
    _ReceiptRecordMethods,
    is_receipt_fingerprint,
)
from loushang.harness.worker.history._retention import (
    AttemptReference,
    RegisteredOrphanReviewMethods,
    RetentionReviewMethods,
    registered_repair_matches_no_effect_closure,
)
from loushang.harness.worker.history._start_gate import (
    _GATED_ACTIVE_PHASES,
    GatedRecoveryReviewMethods,
    OrphanGatedRecoveryReviewMethods,
    _StartGateRecordMethods,
)
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1 as CodingWorkerStartGateRecordV1,
)
from loushang.harness.worker.journal import (
    WorkerAttemptRecordV1,
    WorkerSupervisorJournal,
)
from loushang.harness.worker.payload._records import (
    EmptyPayloadPlan,
    PayloadPlan,
    PayloadReview,
    RegisteredPayloadRepairIntentMethods,
)
from loushang.harness.worker.payload._selected_payload import (
    _MaterializedPayload,
    _PendingPayload,
    bind_selected_payload_request,
    materialize_selected_payload,
    plan_selected_payload_launch,
)
from loushang.harness.worker.payload._storage import (
    _DIR_FLAGS,
    REGISTERED_REPAIR_PREFIX,
    PayloadStorage,
)
from loushang.harness.worker.payload._storage import (
    registered_payload_repair_names as registered_payload_repair_names,
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationCoordinator,
    ProductWorkerActivationReceiptV1,
    WorkerCleanupDebtV1,
    WorkerCleanupSettlementV1,
    _CleanupDebtReason,
)
from loushang.hosting.errors import HostingError
from loushang.hosting.machine_identity import linux_machine_key
from loushang.hosting.service_group import linux_current_boot_id

from ._linux_worker_history import (
    CodingWorkerGatedRecoveryError,
    CodingWorkerGatedRecoveryReviewV1,
    CodingWorkerHistoryRetentionReviewV1,
    HistoryProofBindings,
    _history_proof_bindings,
    require_settled_history,
    review_gated_offline,
    review_history,
    review_history_under_guard,
    unrecognized_worker_state_name,
)
from ._worker_history_access import (
    PosixProductActivationStateStore,
)
from ._worker_payload_records import (
    CodingWorkerPayloadDebtPlanV1,
    CodingWorkerRegisteredOrphanReviewV1,
    CodingWorkerRegisteredPayloadRepairIntentV1,
    CodingWorkerRegisteredRecoveryError,
)
from ._worker_payload_records import (
    CodingWorkerRegisteredPayloadRepairError as CodingWorkerRegisteredPayloadRepairError,
)
from ._worker_payload_records import (
    decode_registered_payload_repair_record as decode_registered_payload_repair_record,
)
from ._worker_payload_records import (
    registered_payload_repair_matches_no_effect_closure as registered_payload_repair_matches_no_effect_closure,
)
from ._worker_product_authority import (
    ClosedProductWorkerCrashRecoveryAuthority,
    _PosixWorkerProductReceiptAuthority,
)
from .product_worker_candidate import (
    ProductWorkerNativeLaunchMaterialFacts,
    ProductWorkerSelectedPayloadFacts,
)

if TYPE_CHECKING:
    from _typeshed import DataclassInstance
HistoryReview = RetentionReviewMethods[AttemptReference]
HistoryT = TypeVar("HistoryT")
_CleanupEvidenceT = TypeVar("_CleanupEvidenceT", bound="CleanupEvidenceAuthority")
_ATTEMPT = re.compile("[0-9a-f]{32}\\Z")
_POSIX_CLEANUP_HOST_DOMAIN = "loushang.coding.worker.cleanup/v1"
_POSIX_CLEANUP_AUTHORITY_ID = "coding.posix-worker.cleanup-evidence.v1"
_POSIX_CLEANUP_AUTHORITY_FINGERPRINT = sha256(
    b"loushang.coding.posix-worker.cleanup-evidence/v1"
).hexdigest()


@dataclass(frozen=True, slots=True)
class RecoveryBindings(Generic[HistoryT]):
    history: HistoryProofBindings[HistoryT]
    registered_review: Callable[..., RegisteredOrphanReviewMethods]
    recovery_error: type[Exception]
    registered_c5_error: type[Exception]
    crash_c5_error: type[Exception]
    evidence_authority_id: str
    evidence_authority_fingerprint: str
    state_store_type: Callable[..., PosixProductActivationStateStore]
    host_domain: str
    cleanup_owner_message: str

    def bind_evidence_type(self, base: type[_CleanupEvidenceT]) -> type[_CleanupEvidenceT]:
        """Keep identity in plain class attributes for the original static admission."""
        return type(
            base.__name__,
            (base,),
            {
                "authority_id": self.evidence_authority_id,
                "authority_fingerprint": self.evidence_authority_fingerprint,
            },
        )

    def activation_coordinator(
        self,
        product: PosixLocalWheelProductSessionOwner,
        evidence: CleanupEvidenceAuthority[HistoryT],
    ) -> ProductWorkerActivationCoordinator:
        return ProductWorkerActivationCoordinator(
            authority=ClosedLinuxCrashRecoveryAuthority(product),
            evidence_authority=evidence,
            trusted_evidence_authority_id=self.evidence_authority_id,
            trusted_evidence_authority_fingerprint=self.evidence_authority_fingerprint,
            state_store=self.state_store_type(product),
        )


class CodingWorkerCrashC5SettlementError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class CodingWorkerRegisteredC5SettlementError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


_c5_sdk_exports: set[int] = set()
for _c5_error, _c5_module in (
    (CodingWorkerCrashC5SettlementError, "crash_c5_settlement"),
    (CodingWorkerRegisteredC5SettlementError, "registered_c5_settlement"),
):
    _restore_identity(
        _c5_error, __name__, f"loushang.coding.package_product_worker_{_c5_module}",
        _c5_sdk_exports,
    )


def bind_coding_registered_recovery(
    *,
    history: HistoryProofBindings[HistoryT],
) -> RecoveryBindings[HistoryT]:
    """Settle registered attempts through the original Product C5 state owner."""
    from ._worker_history_access import CodingProductWorkerActivationStateStore
    return RecoveryBindings(
        history=history,
        registered_review=CodingWorkerRegisteredOrphanReviewV1,
        recovery_error=CodingWorkerRegisteredRecoveryError,
        registered_c5_error=CodingWorkerRegisteredC5SettlementError,
        crash_c5_error=CodingWorkerCrashC5SettlementError,
        evidence_authority_id=_POSIX_CLEANUP_AUTHORITY_ID,
        evidence_authority_fingerprint=_POSIX_CLEANUP_AUTHORITY_FINGERPRINT,
        state_store_type=CodingProductWorkerActivationStateStore,
        host_domain=_POSIX_CLEANUP_HOST_DOMAIN,
        cleanup_owner_message="Coding Worker cleanup requires its Linux Product owner",
    )


_RegisteredReviewT = TypeVar("_RegisteredReviewT", bound=RegisteredOrphanReviewMethods)
_RegisteredAttemptT = TypeVar("_RegisteredAttemptT", bound=_RetainedAttemptFields)
_RegisteredIntentT = TypeVar("_RegisteredIntentT", bound=RegisteredPayloadRepairIntentMethods)


@dataclass(frozen=True, slots=True)
class PosixRegisteredWorkerRecovery(Generic[_RegisteredReviewT, _RegisteredAttemptT, _RegisteredIntentT]):
    """Open the selected Product's recovery bindings at the start of each operation."""

    bindings: Callable[[], RecoveryBindings]

    def review(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
    ) -> _RegisteredReviewT:
        """Join the exact C5, gate, payload and orphan lease without writes."""
        return cast(
            _RegisteredReviewT, review_registered_orphan(self.bindings(), product, attempt_id=attempt_id),
        )

    def repair_orphan(
        self, product: PosixLocalWheelProductSessionOwner, *, expected_review: _RegisteredReviewT,
    ) -> PackageEpochRuntimeLeaseV1:
        """Repair the exact orphan lease while leaving payload and C5 for their owners."""
        return repair_registered_orphan(self.bindings(), product, expected_review=expected_review)

    def read_payload_intent(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
    ) -> _RegisteredIntentT | None:
        """Read the durable repair intent, including during partial stage deletion."""
        return cast(
            "_RegisteredIntentT | None", read_registered_intent(self.bindings(), product, attempt_id=attempt_id),
        )

    def repair_payload(
        self, product: PosixLocalWheelProductSessionOwner, *, expected_review: _RegisteredReviewT,
    ) -> _RegisteredIntentT:
        """Commit the exact repair intent before removing its verified original stage."""
        return cast(
            _RegisteredIntentT, repair_registered_payload(self.bindings(), product, expected_review=expected_review),
        )

    def settle_registered_c5(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
    ) -> _RegisteredAttemptT:
        """Settle a registered attempt with exact no-effect evidence under custody."""
        return cast(
            _RegisteredAttemptT, settle_registered_c5(self.bindings(), product, attempt_id=attempt_id),
        )

    def settle_crash_c5(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
    ) -> _RegisteredAttemptT:
        """Retire and settle C5 under one offline runtime and GC transaction."""
        return cast(
            _RegisteredAttemptT, settle_crash_c5(self.bindings(), product, attempt_id=attempt_id),
        )

    def recover_no_effect(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
    ) -> _RegisteredAttemptT:
        """Retry the lease, payload and C5 settlement using their original owners."""
        return cast(
            _RegisteredAttemptT, recover_registered_no_effect(self.bindings(), product, attempt_id=attempt_id),
        )


def _read_history_receipt(
    bindings: HistoryProofBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    receipt_fingerprint: str,
) -> _ReceiptRecordMethods | None:
    _require_receipt_lookup_input(
        product,
        receipt_fingerprint,
        product_required_message=f"{bindings.product_label} Worker Product owner is required",
        receipt_invalid_message=f"{bindings.product_label} Worker receipt fingerprint is invalid",
    )
    return bindings.receipts(product).find_retained_record(receipt_fingerprint)


class CleanupEvidenceAuthority(Generic[HistoryT]):
    """Revalidate one original Linux attempt before C5 tree settlement."""

    authority_id: ClassVar[str]
    authority_fingerprint: ClassVar[str]

    def __init__(
        self,
        product: PosixLocalWheelProductSessionOwner,
        bindings: RecoveryBindings[HistoryT],
    ) -> None:
        if (
            type(product) is not PosixLocalWheelProductSessionOwner
            or product.policy.product_id != bindings.history.product_id
        ):
            raise ValueError(bindings.cleanup_owner_message)
        product.assert_root_gc_authority_current()
        self._product = product
        self._bindings = bindings

    @property
    def host_identity(self) -> str:
        return linux_machine_key(domain=self._bindings.host_domain)

    @property
    def boot_identity(self) -> str:
        return linux_current_boot_id()

    def current_tree_witness(self, *, attempt_id: str) -> HistoryT:
        """Capture a review that the verifier must reopen and match exactly."""
        return review_history(
            self._bindings.history, self._product, attempt_id=attempt_id
        )

    def _complete_repair_verified(
        self, *, review: HistoryT, receipt_fingerprint: str, attempt_id: str
    ) -> bool:
        facts = cast(HistoryReview, review)
        exact_name = f"worker-complete-repair-{attempt_id}.json"
        matching = tuple(
            (
                name
                for name in facts.retained_payload_repair_reference_names
                if name.endswith(f"-{attempt_id}.json")
            )
        )
        if not matching:
            return True
        if matching != (exact_name,) or facts.attempt_record is None:
            return False
        try:
            with self._product.pinned_state_root_gc_read() as root_fd:
                if self._bindings.history.payload._stage_exists(root_fd, attempt_id):
                    return False
                completed = self._bindings.history.payload.complete.read(
                    root_fd, attempt_id
                )
        except (self._bindings.history.payload.error_type, OSError, ValueError):
            return False
        return bool(
            completed is not None
            and completed[0].attempt_id == attempt_id
            and (completed[0].receipt_fingerprint == receipt_fingerprint)
            and (
                completed[1]
                == sha256(
                    canonical_json_bytes(facts.attempt_record.to_dict())
                ).hexdigest()
            )
        )

    def verify_tree_settlement(
        self,
        *,
        receipt_fingerprint: str,
        attempt_id: str,
        owner_generation: int,
        host_identity: str,
        boot_identity: str,
        witness: object,
        evidence_authority_id: str,
        evidence_authority_fingerprint: str,
    ) -> bool:
        return self._verify_tree_review(
            receipt_fingerprint=receipt_fingerprint,
            attempt_id=attempt_id,
            owner_generation=owner_generation,
            host_identity=host_identity,
            boot_identity=boot_identity,
            witness=witness,
            evidence_authority_id=evidence_authority_id,
            evidence_authority_fingerprint=evidence_authority_fingerprint,
            group_status="absent",
            current_boot_identity=None,
        )

    def _verify_tree_review(
        self,
        *,
        receipt_fingerprint: str,
        attempt_id: str,
        owner_generation: int,
        host_identity: str,
        boot_identity: str,
        witness: object,
        evidence_authority_id: str,
        evidence_authority_fingerprint: str,
        group_status: str,
        current_boot_identity: str | None,
    ) -> bool:
        if (
            type(witness) is not self._bindings.history.review
            or type(receipt_fingerprint) is not str
            or type(attempt_id) is not str
            or (type(owner_generation) is not int)
            or (owner_generation < 1)
            or (type(host_identity) is not str)
            or (type(boot_identity) is not str)
            or (evidence_authority_id != self.authority_id)
            or (evidence_authority_fingerprint != self.authority_fingerprint)
        ):
            return False
        try:
            if host_identity != self.host_identity:
                return False
            if current_boot_identity is None:
                if boot_identity != self.boot_identity:
                    return False
            elif (
                current_boot_identity != self.boot_identity
                or current_boot_identity == boot_identity
            ):
                return False
            fresh = cast(
                HistoryReview, self.current_tree_witness(attempt_id=attempt_id)
            )
        except (HostingError, OSError, RuntimeError, ValueError):
            return False
        if fresh != witness:
            return False
        gate = fresh.gate_record
        supervisor = fresh.attempt_record
        receipt = fresh.receipt_record
        backup = fresh.worker_backup_references
        c5_references = tuple(
            (
                item
                for item in fresh.retained_activation_references
                if item.attempt_id == attempt_id
            )
        )
        return bool(
            gate is not None
            and gate.phase == "bound"
            and (gate.identity is not None)
            and (gate.identity.boot_id == boot_identity)
            and (gate.receipt_fingerprint == receipt_fingerprint)
            and (supervisor is not None)
            and supervisor.process_settled
            and (supervisor.identity_fingerprint == gate.worker_identity_fingerprint)
            and (receipt is not None)
            and (receipt.receipt.fingerprint == receipt_fingerprint)
            and (receipt.receipt.policy.product_id == self._bindings.history.product_id)
            and (receipt.receipt.policy.product_scope_id == gate.scope_id)
            and (receipt.receipt.policy.fingerprint == gate.policy_fingerprint)
            and (fresh.group_status == group_status)
            and (
                group_status != "prior_boot_absent"
                or (
                    fresh.history_stream_revisions_match
                    and fresh.historical_opt_in_verified
                )
            )
            and (len(c5_references) == 1)
            and (c5_references[0].receipt_fingerprint == receipt_fingerprint)
            and (c5_references[0].policy_fingerprint == gate.policy_fingerprint)
            and (c5_references[0].owner_generation == owner_generation)
            and (c5_references[0].host_identity == host_identity)
            and (c5_references[0].boot_identity == boot_identity)
            and (c5_references[0].phase in {"retired", "cleanup_debt", "settled"})
            and (f"worker-payload-{attempt_id}" not in fresh.payload_stage_names)
            and self._complete_repair_verified(
                review=cast(HistoryT, fresh),
                receipt_fingerprint=receipt_fingerprint,
                attempt_id=attempt_id,
            )
            and (not fresh.unrecognized_worker_state_names)
            and (backup is not None)
            and (backup.attempt_id == attempt_id)
            and (backup.worker_backup_supported is False)
            and (not backup.references)
        )

    def verify_changed_boot_absence(
        self,
        *,
        receipt_fingerprint: str,
        attempt_id: str,
        owner_generation: int,
        host_identity: str,
        boot_identity: str,
        current_boot_identity: str,
        witness: object,
        evidence_authority_id: str,
        evidence_authority_fingerprint: str,
    ) -> bool:
        return self._verify_tree_review(
            receipt_fingerprint=receipt_fingerprint,
            attempt_id=attempt_id,
            owner_generation=owner_generation,
            host_identity=host_identity,
            boot_identity=boot_identity,
            witness=witness,
            evidence_authority_id=evidence_authority_id,
            evidence_authority_fingerprint=evidence_authority_fingerprint,
            group_status="prior_boot_absent",
            current_boot_identity=current_boot_identity,
        )

    def verify_registered_lease_expired(self, **_arguments: object) -> bool:
        return False


class ClosedLinuxCrashRecoveryAuthority(
    ClosedProductWorkerCrashRecoveryAuthority[PosixLocalWheelProductSessionOwner]
):
    """Original Linux nominal authority; shared closed-admission program."""

    _admission_error = "Linux crash recovery cannot change Worker admission"

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        super().__init__(product)


class UnderGuardCleanupEvidenceAuthority(CleanupEvidenceAuthority[HistoryT]):
    """Read fresh C5 evidence inside the caller's runtime and GC locks."""

    def __init__(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        bindings: RecoveryBindings[HistoryT],
        active_runtime_lease_ids: tuple[str, ...],
        gc_snapshot: PluginPackageGcReservationSnapshotV1,
    ) -> None:
        CleanupEvidenceAuthority.__init__(self, product, bindings)
        self._active_runtime_lease_ids = active_runtime_lease_ids
        self._gc_snapshot = gc_snapshot

    def current_tree_witness(self, *, attempt_id: str) -> HistoryT:
        return review_history_under_guard(
            self._bindings.history,
            self._product,
            attempt_id=attempt_id,
            active_runtime_lease_ids=self._active_runtime_lease_ids,
            gc_snapshot=self._gc_snapshot,
        )


class RegisteredCleanupEvidenceAuthority(UnderGuardCleanupEvidenceAuthority[HistoryT]):
    def __init__(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        bindings: RecoveryBindings[HistoryT],
        review: RegisteredOrphanReviewMethods,
        active_runtime_lease_ids: tuple[str, ...],
        gc_snapshot: PluginPackageGcReservationSnapshotV1,
    ) -> None:
        UnderGuardCleanupEvidenceAuthority.__init__(
            self,
            product,
            bindings=bindings,
            active_runtime_lease_ids=active_runtime_lease_ids,
            gc_snapshot=gc_snapshot,
        )
        self._registered_review = review

    def _verify_registered_review(
        self,
        *,
        receipt_fingerprint: str,
        attempt_id: str,
        owner_generation: int,
        host_identity: str,
        boot_identity: str,
        current_boot_identity: str,
        witness: object,
        evidence_authority_id: str,
        evidence_authority_fingerprint: str,
    ) -> bool:
        review = self._registered_review
        c5 = review.activation_attempt
        if (
            type(witness) is not self._bindings.history.review
            or c5 is None
            or (not review.payload_repair_candidate)
            or (attempt_id != review.attempt_id)
            or (receipt_fingerprint != c5.receipt_fingerprint)
            or (owner_generation != c5.owner_generation)
            or (host_identity != c5.host_identity)
            or (host_identity != self.host_identity)
            or (boot_identity != c5.boot_identity)
            or (current_boot_identity != review.current_boot_identity)
            or (current_boot_identity != self.boot_identity)
            or (current_boot_identity == boot_identity)
            or (evidence_authority_id != self.authority_id)
            or (evidence_authority_fingerprint != self.authority_fingerprint)
        ):
            return False
        try:
            fresh = self.current_tree_witness(attempt_id=attempt_id)
            if fresh != witness:
                return False
            _require_registered_witness(
                self._bindings, self._product, review=review, witness=fresh
            )
        except (OSError, RuntimeError, ValueError):
            return False
        return True

    def verify_registered_lease_expired(self, **arguments: object) -> bool:
        verify: Callable[..., bool] = self._verify_registered_review
        return verify(**arguments)


def _activation_documents_for(
    journal: SegmentedActivationJournal, attempt_id: str
) -> tuple[Mapping[str, object], ...] | None:
    state = journal.load()
    attempts = None if state is None else state.get("attempts")
    if not isinstance(attempts, Mapping):
        return None
    return tuple(
        item for item in attempts.values()
        if isinstance(item, Mapping) and item.get("attemptId") == attempt_id
    )


def _retained_activation_attempts_for(
    journal: SegmentedActivationJournal, attempt_id: str
) -> tuple[_RetainedAttemptFields, ...]:
    return tuple(
        item for item in journal.retained_attempts_read_only() if item.attempt_id == attempt_id
    )


class _RegisteredHistory(NamedTuple):
    gate: _StartGateRecordMethods | None
    supervisor: WorkerAttemptRecordV1 | None
    activation_attempts: tuple[_RetainedAttemptFields, ...]
    receipt: _ReceiptRecordMethods | None


def _read_registered_history(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    attempt_id: str,
    *,
    registry: PackageEpochRuntimeLeaseRegistry | None = None,
) -> _RegisteredHistory:
    gate = bindings.history.gates(product).current(attempt_id)
    supervisor = bindings.history.supervisor(product).status(attempt_id)
    if registry is None:
        registry = product.epoch_runtime.registry
    journal = bindings.history.open_activation_journal(product, store_id=registry.store_id)
    matching = _retained_activation_attempts_for(journal, attempt_id)
    receipt = (
        None if gate is None else _read_history_receipt(
            bindings.history, product, receipt_fingerprint=gate.receipt_fingerprint
        )
    )
    return _RegisteredHistory(gate, supervisor, matching, receipt)


def _orphan_for_receipt(
    orphans: tuple[PackageEpochRuntimeLeaseV1, ...],
    receipt: _ReceiptRecordMethods | None,
) -> PackageEpochRuntimeLeaseV1 | None:
    if receipt is None:
        return None
    matching = tuple(
        lease for lease in orphans
        if lease.runtime_id == receipt.receipt.policy.product_runtime_id
    )
    return matching[0] if len(matching) == 1 else None


def review_registered_orphan(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
) -> RegisteredOrphanReviewMethods:
    """Join exact C5, gate, payload, and orphan lease without changing them."""
    if (
        not sys.platform.startswith("linux")
        or type(product) is not PosixLocalWheelProductSessionOwner
        or product.policy.product_id != bindings.history.product_id
        or (type(attempt_id) is not str)
        or (_ATTEMPT.fullmatch(attempt_id) is None)
    ):
        raise bindings.recovery_error(
            f"{bindings.history.product_id}_worker_registered_product_unsupported"
        )
    registry = product.epoch_runtime.registry
    orphans = registry.review_orphans(store_id=registry.store_id)
    with product.gc_gate.guard():
        product.assert_root_gc_authority_current()
        gate, supervisor, matching, receipt = _read_registered_history(
            bindings, product, attempt_id, registry=registry
        )
        c5 = matching[0] if len(matching) == 1 else None
        orphan = _orphan_for_receipt(orphans, receipt)
        with product.pinned_state_root_gc_read() as root_fd:
            bindings.history.payload._require_private_visible_root(
                product.state_root, root_fd
            )
            state_names = tuple(os.listdir(root_fd))
            unrecognized = tuple(sorted(filter(unrecognized_worker_state_name, state_names)))
            prior_repair = bindings.history.registered.read(root_fd, attempt_id)
            plan = (
                prior_repair.plan
                if prior_repair is not None
                else bindings.history.payload._verify_debt(root_fd, attempt_id)
                if bindings.history.payload._stage_exists(root_fd, attempt_id)
                else None
            )
        fence = product.epoch_runtime.cutover_result.fence
        if fence is None:
            raise bindings.recovery_error(
                f"{bindings.history.product_id}_worker_registered_fence_unavailable"
            )
        evidence = CleanupEvidenceAuthority(product, bindings)
        product.assert_root_gc_authority_current()
        review = bindings.registered_review(
            attempt_id=attempt_id,
            gate_record=gate,
            activation_attempt=c5,
            supervisor_attempt=supervisor,
            receipt_record=receipt,
            orphan_lease=orphan,
            payload_plan=plan,
            host_identity=evidence.host_identity,
            current_boot_identity=evidence.boot_identity,
            runtime_epoch=fence.epoch,
            store_root_identity=fence.fenced_root_identity,
            unrecognized_worker_state_names=unrecognized,
        )
    repaired = (
        None
        if receipt is None
        else registry.repaired_orphan_for_runtime(
            store_id=registry.store_id,
            runtime_id=receipt.receipt.policy.product_runtime_id,
        )
    )
    return cast(
        RegisteredOrphanReviewMethods,
        replace(
            cast("DataclassInstance", review),
            repaired_orphan_lease=None if repaired is None else repaired[1],
            repaired_owner_revision=None if repaired is None else repaired[0],
        ),
    )


def repair_registered_orphan(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    expected_review: RegisteredOrphanReviewMethods,
) -> PackageEpochRuntimeLeaseV1:
    """Repair only the dead runtime lease; payload and C5 remain separate."""
    if type(expected_review) is not bindings.registered_review:
        raise TypeError("Registered Worker orphan review must be exact")
    current = review_registered_orphan(
        bindings, product, attempt_id=expected_review.attempt_id
    )
    if current != expected_review:
        raise bindings.recovery_error(
            f"{bindings.history.product_id}_worker_registered_review_stale"
        )
    if not current.repair_candidate or current.orphan_lease is None:
        raise bindings.recovery_error(
            f"{bindings.history.product_id}_worker_registered_orphan_unproven"
        )
    product.epoch_runtime.registry.repair_orphan(
        current.orphan_lease.lease_id, require_exclusive_active=True
    )
    return current.orphan_lease


def recover_registered_no_effect(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
) -> _RetainedAttemptFields:
    """Run exact, independently retryable lease, payload, and C5 owners."""
    review = review_registered_orphan(bindings, product, attempt_id=attempt_id)
    if review.repair_candidate:
        repair_registered_orphan(bindings, product, expected_review=review)
        review = review_registered_orphan(bindings, product, attempt_id=attempt_id)
    if review.payload_repair_candidate:
        repair_registered_payload(bindings, product, expected_review=review)
    return settle_registered_c5(bindings, product, attempt_id=attempt_id)


def _expected_intent(
    bindings: RecoveryBindings[HistoryT], review: RegisteredOrphanReviewMethods
) -> RegisteredPayloadRepairIntentMethods:
    if (
        not review.payload_repair_candidate
        or review.payload_plan is None
        or review.gate_record is None
        or (review.receipt_record is None)
        or (review.activation_attempt is None)
        or (review.repaired_orphan_lease is None)
    ):
        raise bindings.history.registered.error_type(
            f"{bindings.history.product_id}_worker_registered_payload_repair_unproven"
        )
    c5 = review.activation_attempt
    create_intent: Callable[..., RegisteredPayloadRepairIntentMethods] = (
        bindings.history.registered_intent_type
    )
    return create_intent(
        plan=review.payload_plan,
        gate_record_digest=review.gate_record.record_digest,
        receipt_record_digest=review.receipt_record.record_digest,
        policy_fingerprint=c5.policy_fingerprint,
        lease_id=review.repaired_orphan_lease.lease_id,
        host_identity=c5.host_identity,
        boot_identity=c5.boot_identity,
        owner_generation=c5.owner_generation,
    )


def read_registered_intent(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
) -> RegisteredPayloadRepairIntentMethods | None:
    """Read the durable record, including during a partial stage deletion."""
    with product.gc_gate.guard():
        product.assert_root_gc_authority_current()
        with product.pinned_state_root_gc_read() as root_fd:
            bindings.history.payload._require_private_visible_root(
                product.state_root, root_fd
            )
            return bindings.history.registered.read(root_fd, attempt_id)


def _require_same_registered_evidence(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    review: RegisteredOrphanReviewMethods,
) -> None:
    gate, supervisor, matching, receipt = _read_registered_history(
        bindings, product, review.attempt_id
    )
    evidence = CleanupEvidenceAuthority(product, bindings)
    if (
        gate != review.gate_record
        or supervisor is not None
        or len(matching) != 1
        or (matching[0] != review.activation_attempt)
        or (receipt != review.receipt_record)
        or (evidence.host_identity != review.host_identity)
        or (evidence.boot_identity != review.current_boot_identity)
    ):
        raise bindings.history.registered.error_type(
            f"{bindings.history.product_id}_worker_registered_payload_repair_stale"
        )


def repair_registered_payload(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    expected_review: RegisteredOrphanReviewMethods,
) -> RegisteredPayloadRepairIntentMethods:
    """Publish exact intent, then remove only the verified original stage."""
    if type(expected_review) is not bindings.registered_review:
        raise TypeError("Registered Worker payload review must be exact")
    intent = _expected_intent(bindings, expected_review)
    journal = bindings.history.registered
    registry = product.epoch_runtime.registry
    with registry.exclusive_runtime_quiescence(store_id=registry.store_id) as quiet:
        if (
            quiet.active_runtime_lease_ids
            or quiet.owner_revision != expected_review.repaired_owner_revision
        ):
            raise journal.error_type(
                f"{bindings.history.product_id}_worker_registered_payload_runtime_changed"
            )
        product.assert_root_gc_authority_current()
        with product.gc_gate.guard(require_write=True):
            _require_same_registered_evidence(bindings, product, expected_review)
            with product.pinned_state_root_gc_read() as root_fd:
                bindings.history.payload._require_private_visible_root(
                    product.state_root, root_fd
                )
                if any(unrecognized_worker_state_name(name) for name in os.listdir(root_fd)):
                    raise journal.error_type(
                        f"{bindings.history.product_id}_worker_registered_payload_inventory_changed"
                    )
                prior = journal.read(root_fd, intent.attempt_id)
                if prior is not None and prior != intent:
                    raise journal.error_type(
                        f"{bindings.history.product_id}_worker_registered_payload_repair_stale"
                    )
                if not bindings.history.payload._stage_exists(
                    root_fd, intent.attempt_id
                ):
                    if prior is None:
                        raise journal.error_type(
                            f"{bindings.history.product_id}_worker_registered_payload_stage_absent"
                        )
                    journal.settle(root_fd, intent.attempt_id, intent)
                    return intent
                if (
                    prior is None
                    and bindings.history.payload._verify_debt(
                        root_fd, intent.attempt_id
                    )
                    != intent.plan
                ):
                    raise journal.error_type(
                        f"{bindings.history.product_id}_worker_registered_payload_plan_stale"
                    )
                stage_name = f"worker-payload-{intent.attempt_id}"
                stage_fd = os.open(stage_name, _DIR_FLAGS, dir_fd=root_fd)
                try:
                    bindings.history.payload._verify_complete_repair_remainder(
                        root_fd, stage_fd, stage_name, intent.plan
                    )
                    journal.publish(root_fd, intent.attempt_id, intent)
                    _require_same_registered_evidence(
                        bindings, product, expected_review
                    )
                    bindings.history.payload._verify_complete_repair_remainder(
                        root_fd, stage_fd, stage_name, intent.plan
                    )
                    if prior is None:
                        bindings.history.payload._remove_verified_stage(
                            root_fd, stage_fd, stage_name, intent.plan
                        )
                    else:
                        bindings.history.payload._remove_partial_stage(
                            root_fd, stage_fd, stage_name, intent.plan.entrypoint
                        )
                finally:
                    os.close(stage_fd)
        product.assert_root_gc_authority_current()
    return intent


def _require_registered_witness(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    review: RegisteredOrphanReviewMethods,
    witness: HistoryT,
) -> None:
    """Accept the one expected transient unbound-gate shape and no other debt."""
    facts = cast(HistoryReview, witness)
    gate = review.gate_record
    receipt = review.receipt_record
    c5 = review.activation_attempt
    if (
        not review.payload_repair_candidate
        or gate is None
        or receipt is None
        or (c5 is None)
        or (facts.gate_record != gate)
        or (facts.receipt_record != receipt)
        or (facts.attempt_record is not None)
        or (not facts.historical_opt_in_verified)
        or (not facts.history_stream_revisions_match)
        or (not facts.global_activation_reference_ids_match)
        or facts.global_unverified_opt_in_references
        or facts.unbound_supervisor_attempt_ids
        or facts.unrecognized_worker_state_names
        or facts.payload_stage_names
        or facts.active_runtime_lease_ids
        or (
            facts.active_activation_references
            != ((receipt.receipt.fingerprint, review.attempt_id),)
        )
        or (review.attempt_id not in facts.receipt_gate_references)
        or (facts.unsettled_receipt_gate_references != (review.attempt_id,))
        or (
            facts.global_unverified_activation_references
            != ((review.attempt_id, "activation_reference_gate_unbound"),)
        )
        or (
            facts.global_unverified_receipt_gate_references
            != ((review.attempt_id, "receipt_reference_gate_unbound"),)
        )
        or (
            tuple(
                (
                    item
                    for item in facts.retained_activation_references
                    if item.attempt_id == review.attempt_id
                )
            )
            != (c5,)
        )
        or (
            tuple(
                (
                    name
                    for name in facts.retained_payload_repair_reference_names
                    if name.endswith(f"-{review.attempt_id}.json")
                )
            )
            != (f"{REGISTERED_REPAIR_PREFIX}{review.attempt_id}.json",)
        )
    ):
        raise bindings.registered_c5_error(
            f"{bindings.history.product_id}_worker_registered_c5_history_unverified"
        )
    backup = facts.worker_backup_references
    if (
        backup is None
        or backup.attempt_id != review.attempt_id
        or backup.worker_backup_supported is not False
        or backup.references
    ):
        raise bindings.registered_c5_error(
            f"{bindings.history.product_id}_worker_registered_c5_backup_unverified"
        )
    with product.pinned_state_root_gc_read() as root_fd:
        if bindings.history.payload._stage_exists(
            root_fd, review.attempt_id
        ) or bindings.history.registered.read(
            root_fd, review.attempt_id
        ) != _expected_intent(bindings, review):
            raise bindings.registered_c5_error(
                f"{bindings.history.product_id}_worker_registered_c5_payload_unverified"
            )


@contextmanager
def _c5_write_guard(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    registry: PackageEpochRuntimeLeaseRegistry,
    *,
    registered_review: RegisteredOrphanReviewMethods | None = None,
) -> Iterator[PackageEpochRuntimeQuiescenceV1]:
    with registry.exclusive_runtime_quiescence(store_id=registry.store_id) as quiet:
        if quiet.active_runtime_lease_ids or (
            registered_review is not None
            and quiet.owner_revision != registered_review.repaired_owner_revision
        ):
            if registered_review is not None:
                raise bindings.registered_c5_error(
                    f"{bindings.history.product_id}_worker_registered_c5_runtime_changed"
                )
            raise bindings.crash_c5_error(
                f"{bindings.history.product_id}_worker_crash_c5_runtime_active"
            )
        with product.gc_gate.guard(require_write=True):
            product.assert_root_gc_authority_current()
            yield quiet
            product.assert_root_gc_authority_current()


def _reopen_settled_registered_c5(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    review: RegisteredOrphanReviewMethods,
) -> _RetainedAttemptFields:
    c5 = review.activation_attempt
    gate = review.gate_record
    receipt = review.receipt_record
    registry = product.epoch_runtime.registry
    if (
        c5 is None
        or gate is None
        or receipt is None
        or (review.supervisor_attempt is not None)
        or (review.repaired_orphan_lease is None)
        or (review.repaired_owner_revision is None)
        or (review.orphan_lease is not None)
        or review.unrecognized_worker_state_names
        or (c5.host_identity != review.host_identity)
        or (c5.boot_identity == review.current_boot_identity)
        or (
            not is_no_effect_closure(
                gate=gate,
                activation=c5,
                supervisor=None,
                receipt=receipt,
                product_id=bindings.history.product_id,
            )
        )
    ):
        raise bindings.registered_c5_error(
            f"{bindings.history.product_id}_worker_registered_c5_recovery_incomplete"
        )
    with _c5_write_guard(bindings, product, registry, registered_review=review):
        with product.pinned_state_root_gc_read() as root_fd:
            intent = bindings.history.registered.read(root_fd, review.attempt_id)
            names = tuple(os.listdir(root_fd))
            if (
                intent is None
                or bindings.history.payload._stage_exists(
                    root_fd, review.attempt_id
                )
                or (
                    not registered_repair_matches_no_effect_closure(
                        intent,
                        gate=gate,
                        receipt=receipt,
                        activation=c5,
                        supervisor=None,
                        product_id=bindings.history.product_id,
                    )
                )
                or (intent.lease_id != review.repaired_orphan_lease.lease_id)
            ):
                raise bindings.registered_c5_error(
                    f"{bindings.history.product_id}_worker_registered_c5_settlement_unverified"
                )
        require_settled_history(bindings.history, product, observed_names=names)
        journal = bindings.history.open_activation_journal(product, store_id=registry.store_id)
        if _retained_activation_attempts_for(journal, review.attempt_id) != (c5,):
            raise bindings.registered_c5_error(
                f"{bindings.history.product_id}_worker_registered_c5_settlement_changed"
            )
        return c5


def settle_registered_c5(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
) -> _RetainedAttemptFields:
    """Reopen exact no-effect evidence under runtime and GC locks, then CAS C5."""
    if (
        not sys.platform.startswith("linux")
        or type(product) is not PosixLocalWheelProductSessionOwner
        or product.policy.product_id != bindings.history.product_id
    ):
        raise bindings.registered_c5_error(
            f"{bindings.history.product_id}_worker_registered_c5_product_unsupported"
        )
    review = review_registered_orphan(bindings, product, attempt_id=attempt_id)
    if (
        review.activation_attempt is not None
        and review.activation_attempt.phase == "settled"
    ):
        return _reopen_settled_registered_c5(bindings, product, review)
    if not review.payload_repair_candidate or review.receipt_record is None:
        raise bindings.registered_c5_error(
            f"{bindings.history.product_id}_worker_registered_c5_recovery_incomplete"
        )
    registry = product.epoch_runtime.registry
    with _c5_write_guard(bindings, product, registry, registered_review=review) as quiet:
        evidence = bindings.bind_evidence_type(RegisteredCleanupEvidenceAuthority)(
            product,
            bindings=bindings,
            review=review,
            active_runtime_lease_ids=quiet.active_runtime_lease_ids,
            gc_snapshot=product.gc_gate.snapshot(),
        )
        witness = evidence.current_tree_witness(attempt_id=attempt_id)
        _require_registered_witness(
            bindings, product, review=review, witness=witness
        )
        journal = bindings.history.open_activation_journal(product, store_id=registry.store_id)
        exact = _activation_documents_for(journal, attempt_id)
        if exact is None:
            raise bindings.registered_c5_error(
                f"{bindings.history.product_id}_worker_registered_c5_state_unavailable"
            )
        if (
            len(exact) != 1
            or exact[0].get("phase") != "registered"
            or exact[0].get("evidenceAuthorityId") != evidence.authority_id
            or (
                exact[0].get("evidenceAuthorityFingerprint")
                != evidence.authority_fingerprint
            )
        ):
            raise bindings.registered_c5_error(
                f"{bindings.history.product_id}_worker_registered_c5_attempt_changed"
            )
        coordinator = bindings.activation_coordinator(product, evidence)
        receipt = review.receipt_record.receipt
        coordinator.recover_registered_no_effect(
            receipt=receipt,
            attempt_id=attempt_id,
            owner_generation=receipt.policy.owner_selection_generation,
            current_boot_identity=evidence.boot_identity,
            witness=witness,
        )
        retained = _retained_activation_attempts_for(journal, attempt_id)
        if (
            len(retained) != 1
            or retained[0].phase != "settled"
            or (not retained[0].no_effect)
        ):
            raise bindings.registered_c5_error(
                f"{bindings.history.product_id}_worker_registered_c5_settlement_unverified"
            )
        return retained[0]


def settle_crash_c5(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
) -> _RetainedAttemptFields:
    """Retire and settle C5 under one offline runtime and GC transaction."""
    if (
        not sys.platform.startswith("linux")
        or type(product) is not PosixLocalWheelProductSessionOwner
        or product.policy.product_id != bindings.history.product_id
    ):
        raise bindings.crash_c5_error(
            f"{bindings.history.product_id}_worker_crash_c5_product_unsupported"
        )
    registry = product.epoch_runtime.registry
    with _c5_write_guard(bindings, product, registry) as quiet:
        return _settle_crash_c5_under_guard(
            bindings,
            product,
            attempt_id=attempt_id,
            active_runtime_lease_ids=quiet.active_runtime_lease_ids,
            gc_snapshot=product.gc_gate.snapshot(),
        )


def _settle_crash_c5_under_guard(
    bindings: RecoveryBindings[HistoryT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
    active_runtime_lease_ids: tuple[str, ...],
    gc_snapshot: PluginPackageGcReservationSnapshotV1,
) -> _RetainedAttemptFields:
    review = review_gated_offline(bindings.history, product, attempt_id=attempt_id)
    gate = review.gate_record
    supervisor = review.attempt_record
    if (
        gate is None
        or gate.phase != "bound"
        or gate.identity is None
        or (supervisor is None)
        or (not supervisor.process_settled)
        or (supervisor.phase != "process_settled")
        or (not review.native_closure_current)
        or (review.group_status not in {"absent", "prior_boot_absent"})
    ):
        raise bindings.crash_c5_error(
            f"{bindings.history.product_id}_worker_crash_c5_recovery_incomplete"
        )
    record = _read_history_receipt(
        bindings.history, product, receipt_fingerprint=gate.receipt_fingerprint
    )
    if (
        record is None
        or record.receipt.policy.product_id != bindings.history.product_id
        or record.receipt.policy.fingerprint != gate.policy_fingerprint
        or (record.receipt.policy.product_scope_id != gate.scope_id)
        or (supervisor.identity_fingerprint != gate.worker_identity_fingerprint)
    ):
        raise bindings.crash_c5_error(
            f"{bindings.history.product_id}_worker_crash_c5_receipt_changed"
        )
    with product.pinned_state_root_gc_read() as root_fd:
        if bindings.history.payload._stage_exists(root_fd, attempt_id):
            raise bindings.crash_c5_error(
                f"{bindings.history.product_id}_worker_crash_c5_payload_live"
            )
        completed = bindings.history.payload.complete.read(root_fd, attempt_id)
    if (
        completed is None
        or completed[0].receipt_fingerprint != record.receipt.fingerprint
        or completed[1]
        != sha256(canonical_json_bytes(supervisor.to_dict())).hexdigest()
    ):
        raise bindings.crash_c5_error(
            f"{bindings.history.product_id}_worker_crash_c5_payload_unproven"
        )
    journal = bindings.history.open_activation_journal(
        product, store_id=product.epoch_runtime.registry.store_id
    )
    retained = _retained_activation_attempts_for(journal, attempt_id)
    if len(retained) != 1:
        raise bindings.crash_c5_error(
            f"{bindings.history.product_id}_worker_crash_c5_attempt_unavailable"
        )
    [c5] = retained
    receipt = record.receipt
    evidence = bindings.bind_evidence_type(UnderGuardCleanupEvidenceAuthority)(
        product,
        bindings=bindings,
        active_runtime_lease_ids=active_runtime_lease_ids,
        gc_snapshot=gc_snapshot,
    )
    if (
        not c5._matches_receipt(receipt, cleanup_contract_version=1)
        or (c5.host_identity != evidence.host_identity)
        or (c5.boot_identity != gate.identity.boot_id)
        or (
            review.group_status == "absent"
            and c5.boot_identity != evidence.boot_identity
        )
        or (
            review.group_status == "prior_boot_absent"
            and c5.boot_identity == evidence.boot_identity
        )
        or (not c5.current)
    ):
        raise bindings.crash_c5_error(
            f"{bindings.history.product_id}_worker_crash_c5_attempt_changed"
        )
    exact = _activation_documents_for(journal, attempt_id)
    if exact is None:
        raise bindings.crash_c5_error(
            f"{bindings.history.product_id}_worker_crash_c5_state_unavailable"
        )
    if (
        len(exact) != 1
        or exact[0].get("evidenceAuthorityId") != evidence.authority_id
        or exact[0].get("evidenceAuthorityFingerprint")
        != evidence.authority_fingerprint
        or (exact[0].get("phase") != c5.phase)
    ):
        raise bindings.crash_c5_error(
            f"{bindings.history.product_id}_worker_crash_c5_evidence_changed"
        )
    if c5.phase == "settled":
        if exact[0].get("cleanupSettlement") is None:
            raise bindings.crash_c5_error(
                f"{bindings.history.product_id}_worker_crash_c5_settlement_unverified"
            )
        return c5
    coordinator = bindings.activation_coordinator(product, evidence)
    generation = receipt.policy.owner_selection_generation
    coordinator.retire_exact(
        receipt=receipt, attempt_id=attempt_id, owner_generation=generation
    )
    coordinator.record_protocol_terminal(
        receipt=receipt, attempt_id=attempt_id, owner_generation=generation
    )
    if review.group_status == "prior_boot_absent":
        if c5.phase != "cleanup_debt":
            coordinator.record_cleanup_debt(
                WorkerCleanupDebtV1(
                    receipt_fingerprint=receipt.fingerprint,
                    attempt_id=attempt_id,
                    owner_generation=generation,
                    host_identity=evidence.host_identity,
                    boot_identity=c5.boot_identity,
                    reason=_CleanupDebtReason.SAME_BOOT_UNKNOWN_TREE,
                )
            )
        witness = evidence.current_tree_witness(attempt_id=attempt_id)
        coordinator.settle_changed_boot_absence(
            receipt=receipt,
            attempt_id=attempt_id,
            owner_generation=generation,
            current_boot_identity=evidence.boot_identity,
            witness=witness,
        )
    else:
        witness = evidence.current_tree_witness(attempt_id=attempt_id)
        coordinator.record_cleanup_settlement(
            WorkerCleanupSettlementV1(
                receipt_fingerprint=receipt.fingerprint,
                attempt_id=attempt_id,
                owner_generation=generation,
                host_identity=evidence.host_identity,
                boot_identity=c5.boot_identity,
                protocol_terminal=True,
                domain_retired=True,
                tree_settled=True,
            ),
            witness=witness,
        )
    [settled] = _retained_activation_attempts_for(journal, attempt_id)
    if settled.phase != "settled":
        raise bindings.crash_c5_error(
            f"{bindings.history.product_id}_worker_crash_c5_settlement_unverified"
        )
    return settled


_PayloadResultT = TypeVar("_PayloadResultT")
_PayloadPlanT = TypeVar("_PayloadPlanT", bound=PayloadPlan)
_EmptyPlanT = TypeVar("_EmptyPlanT", bound=EmptyPayloadPlan)
_UnmarkedReviewT = TypeVar("_UnmarkedReviewT", bound=PayloadReview)
_ReviewedPayloadT = TypeVar(
    "_ReviewedPayloadT", bound=PayloadPlan | EmptyPayloadPlan | PayloadReview
)
_PayloadReviewT = TypeVar("_PayloadReviewT")
_PosixLeaseT = TypeVar(
    "_PosixLeaseT", bound=_MaterializedPayload[ProductWorkerNativeLaunchMaterialFacts]
)
_PosixPendingT = TypeVar("_PosixPendingT", bound=_PendingPayload)
_ReceiptT = TypeVar("_ReceiptT", bound=_ReceiptRecordMethods)
_SelectedT = TypeVar("_SelectedT", bound=ProductWorkerSelectedPayloadFacts)
_NativeT = TypeVar("_NativeT", bound=ProductWorkerNativeLaunchMaterialFacts)


@dataclass(frozen=True, slots=True)
class PosixProductWorkerPayloadRecovery(
    Generic[
        _PayloadPlanT,
        _EmptyPlanT,
        _UnmarkedReviewT,
        _PayloadReviewT,
    ]
):
    """Review and settle durable payload debt under the offline Product guard."""

    storage: PayloadStorage
    supervisor: Callable[[PosixLocalWheelProductSessionOwner], WorkerSupervisorJournal]
    recovery_type: Callable[..., _PayloadReviewT]
    error_prefix: str
    product_required_message: str
    _entry_label: str = "Worker"

    def review_complete(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _PayloadReviewT:
        """Correlate an exact Product stage with its canonical Supervisor journal.

        An absent or failed/fenced attempt does not establish process settlement.
        This review does not authorize deleting the payload or restarting a Worker.
        """
        with (
            self.offline(product),
            self.storage.open_root(lambda: product.state_root) as root_fd,
        ):
            plan, record = _recovery.review_complete(
                self.storage,
                root_fd,
                attempt_id=attempt_id,
                supervisor=lambda: self.supervisor(product),
            )
            return self.recovery_type(
                plan=cast("_PayloadPlanT", plan), attempt_record=record
            )

    def preview_complete(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _PayloadPlanT:
        """Read a complete abandoned stage only while Product Sessions are absent."""
        return cast(
            "_PayloadPlanT",
            self._under_payload_root(
                product, _recovery.preview_complete, attempt_id=attempt_id
            ),
        )

    def preview_empty(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _EmptyPlanT:
        """Review only an empty stage with no durable Supervisor claim."""
        return cast(
            "_EmptyPlanT",
            self._under_payload_root(
                product,
                _recovery.preview_empty,
                attempt_id=attempt_id,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def review_unmarked(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _UnmarkedReviewT:
        """Inspect a nonempty pre-marker stage without granting cleanup authority."""
        return cast(
            "_UnmarkedReviewT",
            self._under_payload_root(
                product,
                _recovery.review_unmarked,
                attempt_id=attempt_id,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def repair_unmarked(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        expected_review: _UnmarkedReviewT,
    ) -> _UnmarkedReviewT:
        """Remove an exact pre-marker stage under offline, unclaimed authority."""
        if not isinstance(
            expected_review,
            cast(type[_UnmarkedReviewT], self.storage.values.review_type),
        ):
            raise TypeError(f"{self._entry_label} unmarked payload review is required")
        return cast(
            "_UnmarkedReviewT",
            self._under_payload_root(
                product,
                _recovery.repair_unmarked,
                require_write=True,
                expected_review=expected_review,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def reopen_unmarked(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _UnmarkedReviewT | None:
        """Reopen a published, completed pre-marker cleanup after a process crash."""
        return cast(
            "_UnmarkedReviewT | None",
            self._under_payload_root(
                product,
                _recovery.reopen_unmarked,
                attempt_id=attempt_id,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def read_unmarked_intent(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _UnmarkedReviewT | None:
        """Read a durable cleanup intent even when its exact stage remains."""
        return cast(
            "_UnmarkedReviewT | None",
            self._under_payload_root(
                product,
                _recovery.read_unmarked_intent,
                attempt_id=attempt_id,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def reopen_empty(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _EmptyPlanT | None:
        """Read a durable repair result only after its exact stage disappeared."""
        return cast(
            "_EmptyPlanT | None",
            self._under_payload_root(
                product,
                _recovery.reopen_empty,
                attempt_id=attempt_id,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def list_complete(
        self, product: PosixLocalWheelProductSessionOwner
    ) -> tuple[_PayloadPlanT, ...]:
        """Enumerate every complete attempt stage under offline Product authority.

        A malformed stage name or body makes the whole inventory unavailable. GC
        and recovery callers must not infer that an unreadable attempt is absent.
        """
        return cast(
            "tuple[_PayloadPlanT, ...]",
            self._under_payload_root(product, _recovery.list_complete),
        )

    def repair_complete(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        expected_plan: _PayloadPlanT,
    ) -> _PayloadPlanT:
        """Delete an exact stage only after its Supervisor recorded process exit."""
        if not isinstance(
            expected_plan, cast(type[_PayloadPlanT], self.storage.values.plan_type)
        ):
            raise TypeError(f"{self._entry_label} payload debt plan is required")
        return cast(
            "_PayloadPlanT",
            self._under_payload_root(
                product,
                _recovery.repair_complete,
                require_write=True,
                expected_plan=expected_plan,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def reopen_complete(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _PayloadPlanT | None:
        """Read one completed, exact payload repair without accepting stage debt."""
        return cast(
            "_PayloadPlanT | None",
            self._under_payload_root(
                product,
                _recovery.reopen_complete,
                attempt_id=attempt_id,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def read_complete_intent(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _PayloadPlanT | None:
        """Read a durable settled cleanup intent while its stage may remain."""
        return cast(
            "_PayloadPlanT | None",
            self._under_payload_root(
                product,
                _recovery.read_complete_intent,
                attempt_id=attempt_id,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def repair_empty(
        self, product: PosixLocalWheelProductSessionOwner, *, expected_plan: _EmptyPlanT
    ) -> _EmptyPlanT:
        """Remove an exact empty stage only when Supervisor never claimed it."""
        if not isinstance(
            expected_plan, cast(type[_EmptyPlanT], self.storage.values.empty_type)
        ):
            raise TypeError(f"{self._entry_label} empty payload debt plan is required")
        return cast(
            "_EmptyPlanT",
            self._under_payload_root(
                product,
                _recovery.repair_empty,
                require_write=True,
                expected_plan=expected_plan,
                supervisor=lambda: self.supervisor(product),
            ),
        )

    def repair_reviewed(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        stage: Literal["complete", "empty", "unmarked"],
        attempt_id: str,
        expected_fingerprint: str,
        stale_error: Callable[[str], Exception],
    ) -> _PayloadPlanT | _EmptyPlanT | _UnmarkedReviewT:
        """Replay an exact repair or recheck its current preview, then settle."""

        def require_review(plan: _ReviewedPayloadT) -> _ReviewedPayloadT:
            if plan.fingerprint != expected_fingerprint:
                raise stale_error(self.error_prefix + "_debt_plan_stale")
            return plan

        if stage == "complete":
            complete = self.read_complete_intent(product, attempt_id=attempt_id)
            if complete is None:
                complete = self.preview_complete(product, attempt_id=attempt_id)
            return self.repair_complete(product, expected_plan=require_review(complete))
        if stage == "empty":
            empty = self.reopen_empty(product, attempt_id=attempt_id)
            if empty is None:
                empty = self.preview_empty(product, attempt_id=attempt_id)
            return self.repair_empty(product, expected_plan=require_review(empty))
        if stage == "unmarked":
            unmarked = self.read_unmarked_intent(product, attempt_id=attempt_id) or (
                self.review_unmarked(product, attempt_id=attempt_id)
            )
            return self.repair_unmarked(
                product, expected_review=require_review(unmarked)
            )
        raise ValueError("Worker payload stage kind is unsupported")

    @contextmanager
    def offline(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        require_write: bool = False,
    ) -> Iterator[None]:
        if not isinstance(product, PosixLocalWheelProductSessionOwner):
            raise TypeError(self.product_required_message)
        with hold_offline_product_gc_guard(
            product,
            active_error=lambda: self.storage.error_type(self.error_prefix + "_runtime_active"),
            require_write=require_write,
        ):
            yield

    def _under_payload_root(
        self,
        product: PosixLocalWheelProductSessionOwner,
        operation: Callable[..., _PayloadResultT],
        *,
        require_write: bool = False,
        **arguments: object,
    ) -> _PayloadResultT:
        # Only the fixed named methods select a complete existing Worker program.
        # No caller supplies individual stages, facts, cleanup or publication.
        with (
            self.offline(product, require_write=require_write),
            self.storage.open_root(lambda: product.state_root) as root_fd,
        ):
            return operation(self.storage, root_fd, **arguments)


_GatedReviewT = TypeVar("_GatedReviewT", bound=GatedRecoveryReviewMethods)
_GatedOrphanT = TypeVar("_GatedOrphanT", bound=OrphanGatedRecoveryReviewMethods)


@dataclass(frozen=True, slots=True)
class PosixProductWorkerPayloadCustody(Generic[_PosixLeaseT, _PosixPendingT]):
    """Prepare one selected live launch against the original payload owner."""

    recovery: PosixProductWorkerPayloadRecovery
    lease_type: Callable[..., _PosixLeaseT]
    pending_type: type[_PosixPendingT]
    receipt_error_type: type[Exception]
    stale_message: str
    _entry_receipt_owner_type: type[object]

    @contextmanager
    def materialize(
        self,
        *,
        receipt_owner: _PosixWorkerProductReceiptAuthority[
            _ReceiptT, _SelectedT, _NativeT
        ],
        receipt: ProductWorkerActivationReceiptV1,
        attempt_id: str,
    ) -> Iterator[_PosixLeaseT]:
        """Copy a current Product selection into one private, exact attempt root."""
        if not isinstance(receipt_owner, self._entry_receipt_owner_type):
            raise TypeError(f"{self.recovery._entry_label} Product receipt owner is required")
        if not isinstance(attempt_id, str) or _ATTEMPT.fullmatch(attempt_id) is None:
            raise ValueError(f"{self.recovery._entry_label} attempt identity is invalid")
        product = receipt_owner.product_owner
        state_root = product.state_root
        with materialize_selected_payload(
            self.recovery.storage,
            root=state_root,
            authority=receipt_owner,
            receipt=receipt,
            attempt_id=attempt_id,
            guard=lambda write: (
                product.gc_gate.guard(require_write=True)
                if write
                else product.gc_gate.guard()
            ),
            assert_current=lambda: product.assert_root_gc_authority_current(),
            supervisor=lambda: self.recovery.supervisor(product),
            lease_factory=self.lease_type,
            error_prefix=self.recovery.error_prefix,
        ) as lease:
            yield lease

    def plan(
        self,
        *,
        receipt_owner: _PosixWorkerProductReceiptAuthority[
            _ReceiptT, _SelectedT, _NativeT
        ],
        receipt: ProductWorkerActivationReceiptV1,
        attempt_id: str,
    ) -> _PosixPendingT:
        """Read current Product authority without creating a payload or Worker."""
        if (
            not isinstance(receipt_owner, self._entry_receipt_owner_type)
            or not isinstance(receipt, ProductWorkerActivationReceiptV1)
            or type(attempt_id) is not str
            or _ATTEMPT.fullmatch(attempt_id) is None
        ):
            raise TypeError(
                f"{self.recovery._entry_label} pending launch requires Product evidence"
            )
        product = receipt_owner.product_owner
        return plan_selected_payload_launch(
            self.recovery.storage,
            authority=receipt_owner,
            receipt=receipt,
            attempt_id=attempt_id,
            guard=lambda write: (
                product.gc_gate.guard(require_write=True)
                if write
                else product.gc_gate.guard()
            ),
            assert_current=lambda: product.assert_root_gc_authority_current(),
            supervisor=lambda: self.recovery.supervisor(product),
            pending_factory=cast(Callable[..., _PosixPendingT], self.pending_type),
            error_prefix=self.recovery.error_prefix,
        )

    def bind(
        self,
        *,
        receipt_owner: _PosixWorkerProductReceiptAuthority[
            _ReceiptT, _SelectedT, _NativeT
        ],
        receipt: ProductWorkerActivationReceiptV1,
        payload_lease: _PosixLeaseT,
        supervisor_epoch: int,
        pending_launch: _PosixPendingT | None = None,
    ) -> ManagedWorkerLaunchRequestV1:
        """Bind the Product receipt and live payload copy to one supervised attempt."""
        if (
            not isinstance(receipt_owner, self._entry_receipt_owner_type)
            or not isinstance(receipt, ProductWorkerActivationReceiptV1)
            or not isinstance(payload_lease, cast(type[_PosixLeaseT], self.lease_type))
        ):
            raise self.recovery.storage.error_type(self.recovery.error_prefix + "_binding_mismatch")
        if (
            payload_lease.receipt_fingerprint != receipt.fingerprint
            or payload_lease.runtime.package_root
            != receipt_owner.product_owner.state_root
            / f"worker-payload-{payload_lease.attempt_id}"
        ):
            raise self.recovery.storage.error_type(self.recovery.error_prefix + "_binding_mismatch")
        return bind_selected_payload_request(
            self.recovery.storage,
            authority=receipt_owner,
            receipt=receipt,
            payload_lease=payload_lease,
            supervisor_epoch=supervisor_epoch,
            pending_launch=pending_launch,
            pending_type=self.pending_type,
            guard=lambda write: (
                receipt_owner.product_owner.gc_gate.guard(require_write=True)
                if write
                else receipt_owner.product_owner.gc_gate.guard()
            ),
            supervisor=lambda: self.recovery.supervisor(receipt_owner.product_owner),
            receipt_error_type=self.receipt_error_type,
            stale_message=self.stale_message,
            error_prefix=self.recovery.error_prefix,
        )

def read_gated_review_under_guard(
    history: Callable[[], HistoryProofBindings[HistoryT]],
    product: PosixLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
) -> GatedRecoveryReviewMethods:
    return cast(
        GatedRecoveryReviewMethods,
        review_gated_offline(history(), product, attempt_id=attempt_id),
    )


@dataclass(frozen=True, slots=True)
class PosixWorkerGatedRecovery(Generic[HistoryT, _GatedReviewT, _GatedOrphanT]):
    """Join the start gate, retained receipt, orphan lease and staged payload."""

    history: Callable[[], HistoryProofBindings[HistoryT]]
    custody: PosixProductWorkerPayloadRecovery
    gated_review_type: type[_GatedReviewT]
    orphan_type: type[_GatedOrphanT]
    payload_plan_type: type[PayloadPlan]
    error_type: type[RuntimeError]
    error_prefix: str
    abandoned_failure_code: str
    receipt_invalid_message: str

    def failure(self, code: str) -> RuntimeError:
        return self.error_type(f"{self.error_prefix}_{code}")

    def _read_review(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _GatedReviewT:
        return cast(
            _GatedReviewT,
            read_gated_review_under_guard(self.history, product, attempt_id=attempt_id),
        )

    def _read_receipt(
        self, product: PosixLocalWheelProductSessionOwner, *, receipt_fingerprint: str
    ) -> _ReceiptRecordMethods | None:
        _require_receipt_lookup_input(
            product,
            receipt_fingerprint,
            product_required_message=self.custody.product_required_message,
            receipt_invalid_message=self.receipt_invalid_message,
        )
        return (
            self.history().receipts(product).find_retained_record(receipt_fingerprint)
        )

    def review_orphan(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _GatedOrphanT:
        """Join orphan facts without repairing the lease or settling the attempt."""
        if not isinstance(product, PosixLocalWheelProductSessionOwner):
            raise TypeError(self.custody.product_required_message)
        registry = product.epoch_runtime.registry
        orphans = registry.review_orphans(store_id=registry.store_id)
        with product.gc_gate.guard():
            product.assert_root_gc_authority_current()
            gated = self._read_review(product, attempt_id=attempt_id)
            gate = gated.gate_record
            receipt = (
                None
                if gate is None
                else self._read_receipt(
                    product,
                    receipt_fingerprint=gate.receipt_fingerprint,
                )
            )
            orphan = _orphan_for_receipt(orphans, receipt)
            plan = None
            if gate is not None:
                with self.custody.storage.open_root(
                    lambda: product.state_root
                ) as root_fd:
                    plan = self.custody.storage._verify_debt(root_fd, gate.attempt_id)
            fence = product.epoch_runtime.cutover_result.fence
            assert fence is not None
            make_review = cast("Callable[..., _GatedOrphanT]", self.orphan_type)
            return make_review(
                gated_review=gated,
                receipt_record=receipt,
                orphan_lease=orphan,
                payload_plan=plan,
                current_runtime_epoch=fence.epoch,
                current_store_root_identity=fence.fenced_root_identity,
            )

    def repair_orphan(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        expected_review: _GatedOrphanT,
    ) -> PackageEpochRuntimeLeaseV1:
        """Repair only the dead lease after a fresh review of the exact evidence."""
        if type(expected_review) is not self.orphan_type:
            raise TypeError("Worker orphan runtime repair requires an exact review")
        current = self.review_orphan(
            product, attempt_id=expected_review.gated_review.attempt_id
        )
        if current != expected_review:
            raise self.failure("orphan_runtime_review_stale")
        if not current.repair_candidate or current.orphan_lease is None:
            raise self.failure("orphan_runtime_unproven")
        product.epoch_runtime.registry.repair_orphan(current.orphan_lease.lease_id)
        return current.orphan_lease

    def review(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _GatedReviewT:
        """Reopen exact histories while Product runtimes are quiescent."""
        with self.custody.offline(product):
            return self._read_review(product, attempt_id=attempt_id)

    def review_payload(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> tuple[_GatedReviewT, PayloadPlan, str]:
        """Make the operator review identity over the existing read-only facts."""
        review = self.review(product, attempt_id=attempt_id)
        plan = self.custody.preview_complete(product, attempt_id=attempt_id)
        fence = product.epoch_runtime.cutover_result.fence
        if fence is None:
            raise ValueError(
                f"{self.custody._entry_label} Worker Product fence is unavailable"
            )
        return (
            review,
            plan,
            review.payload_settlement_review_id(
                product_scope_id=product.policy.project_scope_id,
                store_root_identity=fence.fenced_root_identity,
                plan=plan,
            ),
        )

    def settle(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        expected_review: _GatedReviewT,
        expected_plan: PayloadPlan,
    ) -> WorkerAttemptRecordV1:
        """Settle proven process exit without deleting the payload."""
        if (
            type(expected_review) is not self.gated_review_type
            or type(expected_plan) is not self.payload_plan_type
        ):
            raise TypeError("Worker gated recovery requires exact review and debt plan")
        with self.custody.offline(product):
            current = self._read_review(product, attempt_id=expected_review.attempt_id)
            if current != expected_review:
                raise self.failure("gated_recovery_review_stale")
            if not current.settlement_candidate:
                raise self.failure("gated_recovery_unproven")
            gate = current.gate_record
            attempt = current.attempt_record
            assert gate is not None and attempt is not None
            if expected_plan.attempt_id != gate.attempt_id:
                raise self.failure("gated_recovery_attempt_mismatch")
            with self.custody.storage.open_root(lambda: product.state_root) as root_fd:
                plan = self.custody.storage._verify_debt(root_fd, gate.attempt_id)
                if (
                    plan != expected_plan
                    or plan.receipt_fingerprint != gate.receipt_fingerprint
                ):
                    raise self.failure("gated_recovery_payload_mismatch")
                journal = self.custody.supervisor(product)
                if attempt.phase in _GATED_ACTIVE_PHASES:
                    attempt = journal.transition(
                        gate.attempt_id,
                        expected_phase=attempt.phase,
                        next_phase="failed",
                        expected_record_revision=attempt.record_revision,
                        expected_supervisor_epoch=attempt.supervisor_epoch,
                        failure_code=self.abandoned_failure_code,
                    )
                return journal.transition(
                    gate.attempt_id,
                    expected_phase=attempt.phase,
                    next_phase="process_settled",
                    expected_record_revision=attempt.record_revision,
                    expected_supervisor_epoch=attempt.supervisor_epoch,
                    failure_code=attempt.failure_code,
                )


@history_record
class CodingWorkerOrphanRuntimeReviewV1(OrphanGatedRecoveryReviewMethods):
    """Pre-quiescence join for one crashed Product Worker runtime lease."""

    gated_review: CodingWorkerGatedRecoveryReviewV1
    receipt_record: CodingWorkerReceiptRecordV1 | None
    payload_plan: CodingWorkerPayloadDebtPlanV1 | None
    _product_id = "coding"


_restore_identity(
    CodingWorkerOrphanRuntimeReviewV1, __name__,
    "loushang.coding.package_product_worker_start_gate_recovery", set(),
)


def _recovery_bindings() -> RecoveryBindings[CodingWorkerHistoryRetentionReviewV1]:
    return bind_coding_registered_recovery(history=_history_proof_bindings())


_REGISTERED_RECOVERY: PosixRegisteredWorkerRecovery[
    CodingWorkerRegisteredOrphanReviewV1,
    CodingProductWorkerRetainedAttemptV1,
    CodingWorkerRegisteredPayloadRepairIntentV1,
] = PosixRegisteredWorkerRecovery(bindings=_recovery_bindings)


def review_coding_product_worker_registered_orphan(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
) -> CodingWorkerRegisteredOrphanReviewV1:
    return _REGISTERED_RECOVERY.review(product, attempt_id=attempt_id)


def repair_coding_product_worker_registered_orphan(
    product: PosixLocalWheelProductSessionOwner, *,
    expected_review: CodingWorkerRegisteredOrphanReviewV1,
) -> PackageEpochRuntimeLeaseV1:
    return _REGISTERED_RECOVERY.repair_orphan(product, expected_review=expected_review)


def recover_coding_product_worker_registered_no_effect(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
) -> CodingProductWorkerRetainedAttemptV1:
    return _REGISTERED_RECOVERY.recover_no_effect(product, attempt_id=attempt_id)


def settle_coding_product_worker_crash_c5(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
) -> CodingProductWorkerRetainedAttemptV1:
    return _REGISTERED_RECOVERY.settle_crash_c5(product, attempt_id=attempt_id)


def settle_coding_product_worker_registered_c5(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
) -> CodingProductWorkerRetainedAttemptV1:
    return _REGISTERED_RECOVERY.settle_registered_c5(product, attempt_id=attempt_id)


def read_coding_product_worker_registered_payload_repair_intent(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str,
) -> CodingWorkerRegisteredPayloadRepairIntentV1 | None:
    return _REGISTERED_RECOVERY.read_payload_intent(product, attempt_id=attempt_id)


def repair_coding_product_worker_registered_payload_debt(
    product: PosixLocalWheelProductSessionOwner, *,
    expected_review: CodingWorkerRegisteredOrphanReviewV1,
) -> CodingWorkerRegisteredPayloadRepairIntentV1:
    return _REGISTERED_RECOVERY.repair_payload(product, expected_review=expected_review)


# Compatibility exports have concrete signatures and can be pickled at the
# original SDK paths. New callers invoke the recovery owner directly.
for _operation, _legacy_name in (
    (review_coding_product_worker_registered_orphan, "registered_recovery"),
    (repair_coding_product_worker_registered_orphan, "registered_recovery"),
    (recover_coding_product_worker_registered_no_effect, "registered_recovery"),
    (settle_coding_product_worker_crash_c5, "crash_c5_settlement"),
    (settle_coding_product_worker_registered_c5, "registered_c5_settlement"),
    (read_coding_product_worker_registered_payload_repair_intent, "registered_payload_repair"),
    (repair_coding_product_worker_registered_payload_debt, "registered_payload_repair"),
):
    _restore_identity(
        _operation, __name__, f"loushang.coding.package_product_worker_{_legacy_name}", set(),
    )


def bind_coding_posix_gated_recovery(
    custody: PosixProductWorkerPayloadRecovery,
) -> PosixWorkerGatedRecovery[
    CodingWorkerHistoryRetentionReviewV1,
    CodingWorkerGatedRecoveryReviewV1,
    CodingWorkerOrphanRuntimeReviewV1,
]:
    """Recover a gated attempt against the same payload authority used at launch."""
    return PosixWorkerGatedRecovery(
        history=_history_proof_bindings,
        custody=custody,
        gated_review_type=CodingWorkerGatedRecoveryReviewV1,
        orphan_type=CodingWorkerOrphanRuntimeReviewV1,
        payload_plan_type=CodingWorkerPayloadDebtPlanV1,
        error_type=CodingWorkerGatedRecoveryError,
        error_prefix="coding_worker",
        abandoned_failure_code="coding_worker_host_lost",
        receipt_invalid_message="Coding Worker receipt fingerprint is invalid",
    )


def _require_receipt_lookup_input(
    product: PosixLocalWheelProductSessionOwner,
    receipt_fingerprint: str,
    *,
    product_required_message: str,
    receipt_invalid_message: str,
) -> None:
    if not isinstance(product, PosixLocalWheelProductSessionOwner):
        raise TypeError(product_required_message)
    if not is_receipt_fingerprint(receipt_fingerprint):
        raise ValueError(receipt_invalid_message)


class CodingPosixWorkerCleanupEvidenceAuthority(
    CleanupEvidenceAuthority[CodingWorkerHistoryRetentionReviewV1]
):
    """Revalidate one original Linux attempt before C5 tree settlement."""

    authority_id = _POSIX_CLEANUP_AUTHORITY_ID
    authority_fingerprint = _POSIX_CLEANUP_AUTHORITY_FINGERPRINT

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        super().__init__(product, bind_coding_registered_recovery(history=_history_proof_bindings()))


_restore_identity(
    CodingPosixWorkerCleanupEvidenceAuthority, __name__,
    "loushang.coding.package_product_worker_cleanup_evidence", set(),
)
