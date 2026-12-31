"""Offline Linux Worker recovery over the existing Product and Worker owners.

Lease repair, payload repair and C5 CAS remain independent durable operations.
Bindings contain product values, actual DTO/errors and original owner types;
all evidence reads and mutations execute here, never through Code IO callbacks.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Generic, Literal, TypeVar, cast

import loushang.harness.worker.payload._recovery as _recovery
from loushang.harness.package_product.gc.custody import hold_offline_product_gc_guard
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner as PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_worker_candidate import (
    ProductWorkerNativeLaunchMaterialFacts,
    ProductWorkerSelectedPayloadFacts,
)
from loushang.harness.package_product.worker.authority.receipts import (
    _PosixWorkerProductReceiptAuthority,
)
from loushang.harness.package_product.worker.history.posix_proof import (
    HistoryProofBindings,
    review_gated_offline,
)
from loushang.harness.package_product.worker.posix.history import (
    CodingWorkerGatedRecoveryError,
    CodingWorkerGatedRecoveryReviewV1,
    CodingWorkerHistoryRetentionReviewV1,
    _history_proof_bindings,
)
from loushang.harness.package_product.worker.recovery.payload_records import (
    CodingWorkerPayloadDebtPlanV1,
)
from loushang.harness.package_product.worker.recovery.payload_records import (
    CodingWorkerRegisteredOrphanReviewV1 as CodingWorkerRegisteredOrphanReviewV1,
)
from loushang.harness.package_product.worker.recovery.payload_records import (
    CodingWorkerRegisteredPayloadRepairError as CodingWorkerRegisteredPayloadRepairError,
)
from loushang.harness.package_product.worker.recovery.payload_records import (
    CodingWorkerRegisteredPayloadRepairIntentV1 as CodingWorkerRegisteredPayloadRepairIntentV1,
)
from loushang.harness.package_product.worker.recovery.payload_records import (
    CodingWorkerRegisteredRecoveryError as CodingWorkerRegisteredRecoveryError,
)
from loushang.harness.package_product.worker.recovery.payload_records import (
    decode_registered_payload_repair_record as decode_registered_payload_repair_record,
)
from loushang.harness.package_product.worker.recovery.payload_records import (
    registered_payload_repair_matches_no_effect_closure as registered_payload_repair_matches_no_effect_closure,
)
from loushang.harness.package_product.worker.recovery.registered import (
    _ATTEMPT,
    _POSIX_CLEANUP_AUTHORITY_FINGERPRINT,
    _POSIX_CLEANUP_AUTHORITY_ID,
    CleanupEvidenceAuthority,
    HistoryT,
    PosixRegisteredWorkerRecovery,
    RecoveryBindings,
    _orphan_for_receipt,
    _require_receipt_lookup_input,
    bind_coding_registered_recovery,
)
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochRuntimeLeaseV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.contracts import ManagedWorkerLaunchRequestV1
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1,
    _ReceiptRecordMethods,
)
from loushang.harness.worker.history._start_gate import (
    _GATED_ACTIVE_PHASES,
    GatedRecoveryReviewMethods,
    OrphanGatedRecoveryReviewMethods,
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
)
from loushang.harness.worker.payload._selected_payload import (
    _MaterializedPayload,
    _PendingPayload,
    bind_selected_payload_request,
    materialize_selected_payload,
    plan_selected_payload_launch,
)
from loushang.harness.worker.payload._storage import (
    PayloadStorage,
)
from loushang.harness.worker.payload._storage import (
    registered_payload_repair_names as registered_payload_repair_names,
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationReceiptV1,
)
from loushang.hosting.machine_identity import linux_machine_key as linux_machine_key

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
    (settle_coding_product_worker_crash_c5, "crash_c5_settlement"),
    (settle_coding_product_worker_registered_c5, "registered_c5_settlement"),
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


class CodingPosixWorkerCleanupEvidenceAuthority(
    CleanupEvidenceAuthority[CodingWorkerHistoryRetentionReviewV1]
):
    """Revalidate one original Linux attempt before C5 tree settlement."""

    authority_id = _POSIX_CLEANUP_AUTHORITY_ID
    authority_fingerprint = _POSIX_CLEANUP_AUTHORITY_FINGERPRINT

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        super().__init__(product, bind_coding_registered_recovery(history=_history_proof_bindings()))


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._linux_worker_recovery"
)
