"""Read Windows attempt journals and their retirement proofs."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Generic, NamedTuple, Protocol, TypeVar, cast

from loushang.harness.package_product.migration.runtime import (
    windows_fenced_runtime_quiescence,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.worker.history.access import (
    WORKER_OPT_IN_JOURNAL_NAME,
    bind_windows_product_worker_journal,
)
from loushang.harness.package_product.worker.windows.attempt import (
    WindowsProductWorkerIntentRecords,
    _ReceiptJournalFactory,
    _ReceiptJournalReader,
    _WindowsInventoryReader,
    is_attempt_id,
    is_windows_product,
    read_windows_product_worker_attempts,
)
from loushang.harness.package_product.worker.windows.history import (
    ObserveWindowsWorkerBackup,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationSnapshotV1,
)
from loushang.harness.plugin_management.records import PluginPackageRevisionRefV1
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochRuntimeLeaseV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
    windows_listdir_at,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.worker._windows_provisioning_journal import (
    WindowsWorkerProvisioningAttemptV1,
    inspect_windows_worker_provisioning_attempts,
)
from loushang.harness.worker.activation_state_journal import _StateRecord
from loushang.harness.worker.history._activation import (
    _RetainedAttemptFields,
    project_retained_attempts,
)
from loushang.harness.worker.history._opt_in import _OptInDecisionMethods
from loushang.harness.worker.history._receipts import (
    WORKER_RECEIPT_JOURNAL_NAME,
    _ReceiptRecordMethods,
    first_receipt_record,
)
from loushang.harness.worker.history._retention import (
    AttemptReference,
    gc_revision_refs,
    matching_attempt_gc_refs,
)
from loushang.harness.worker.history._windows_launch_intent_base import (
    WindowsLaunchIntentMethods,
)
from loushang.harness.worker.history._windows_product_journals import (
    WindowsSupervisorJournal,
)
from loushang.harness.worker.history._windows_recovery import (
    WindowsRecoveryAdmission,
    WindowsRecoveryAttemptV1,
    _valid_crash_effect_history,
    _WindowsOrphanRuntimeReviewMethods,
    project_windows_recovery_attempts,
    project_windows_worker_attempt_references,
    require_windows_worker_c5_gc_history,
)
from loushang.harness.worker.history._windows_semantic_contracts import (
    _RecoveryFacts,
    _WorkerBackupObservationFacts,
    find_unique_worker_attempt,
)
from loushang.harness.worker.history._windows_sources import (
    WINDOWS_WORKER_BASE_STAGE_NAMES,
    WINDOWS_WORKER_HISTORY_CHECKPOINT_NAME,
    WINDOWS_WORKER_HISTORY_PREPARATION_NAME,
    windows_worker_history_names,
)
from loushang.harness.worker.history._windows_stage_review_wire import (
    _WindowsCompleteStageReviewMethods,
    _WindowsPartialStageReviewMethods,
    _WindowsReservedStageReviewMethods,
)
from loushang.harness.worker.journal import WorkerAttemptRecordV1
from loushang.hosting import observe_windows_worker_job_absent


class _OptInHistory(Protocol):
    def history_read_only(
        self, *, directory_fd: int
    ) -> tuple[_OptInDecisionMethods, ...]: ...


class _ActivationHistory(Protocol):
    def load(self) -> Mapping[str, object] | None: ...
    def retained_attempts_read_only(self) -> tuple[_RetainedAttemptFields, ...]: ...
    def records_with_presence_read_only(
        self,
    ) -> tuple[bool, tuple[_StateRecord, ...]]: ...


_AttemptT = TypeVar("_AttemptT", bound=WindowsRecoveryAttemptV1)

_SnapshotT = TypeVar("_SnapshotT", bound=_RecoveryFacts)


class _WindowsAttemptReferenceFacts(AttemptReference, Protocol):
    @property
    def attempt_id(self) -> str: ...


_ReferenceFactT = TypeVar("_ReferenceFactT", bound=_WindowsAttemptReferenceFacts)


@dataclass(frozen=True, init=False, repr=False, eq=False)
class WindowsAttemptGcObservationFields:
    """Read-only Worker evidence joined to the current GC reservations."""

    __slots__ = ()
    attempt_reference: _WindowsAttemptReferenceFacts
    active_gc_reservation_count: int
    gc_reservation_revision: int
    matching_revision_refs: tuple[PluginPackageRevisionRefV1, ...]
    worker_backup_references: _WorkerBackupObservationFacts


_ObservationT = TypeVar("_ObservationT")
_OrphanReviewT = TypeVar("_OrphanReviewT", bound=_WindowsOrphanRuntimeReviewMethods)


class _AttemptFact(Protocol):
    @property
    def attempt_id(self) -> str: ...


@dataclass(frozen=True, slots=True)
class WindowsProductWorkerHistoryJournals(
    Generic[_AttemptT, _SnapshotT, _ReferenceFactT, _ObservationT, _OrphanReviewT]
):
    """Read-only recovery joins over the original nominal journal family."""

    opt_in: Callable[..., _OptInHistory]
    receipt: _ReceiptJournalFactory[_ReceiptRecordMethods]
    activation: Callable[[WindowsLocalWheelProductSessionOwner], _ActivationHistory]
    supervisor: Callable[
        [WindowsLocalWheelProductSessionOwner], WindowsSupervisorJournal
    ]
    retained_type: type[_RetainedAttemptFields]
    orphan_review_type: Callable[[], type[_OrphanReviewT]]

    product_id: str
    admission: WindowsRecoveryAdmission[_AttemptT]
    snapshot_type: Callable[..., _SnapshotT]
    reference_type: Callable[..., _ReferenceFactT]
    observation_type: Callable[..., _ObservationT]
    retirement_proofs: Callable[[], WindowsWorkerRetirementProofs]
    inspect_payload_stages: _WindowsInventoryReader[_AttemptFact]
    intent_records: WindowsProductWorkerIntentRecords[WindowsLaunchIntentMethods]
    observe_backup: ObserveWindowsWorkerBackup
    error_prefix: str

    def accepts_product(self, product: WindowsLocalWheelProductSessionOwner) -> bool:
        return is_windows_product(
            product, self.product_id, os.name, WindowsLocalWheelProductSessionOwner,
        )

    def _require_product(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        message: str,
        *,
        check_product: bool = True,
    ) -> None:
        if not is_windows_product(
            product, self.product_id, os.name, WindowsLocalWheelProductSessionOwner,
            check_product=check_product,
        ):
            raise OSError(message)

    def receipt_journal(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> _ReceiptJournalReader[_ReceiptRecordMethods]:
        return bind_windows_product_worker_journal(self.receipt, product, WORKER_RECEIPT_JOURNAL_NAME)

    def opt_in_journal(self, product: WindowsLocalWheelProductSessionOwner) -> _OptInHistory:
        return bind_windows_product_worker_journal(self.opt_in, product, WORKER_OPT_IN_JOURNAL_NAME)

    def observe_job_absence(self, job_name: str | None) -> bool | None:
        """Keep an unavailable native observation distinct from proven absence."""
        if job_name is None:
            return None
        try:
            return observe_windows_worker_job_absent(job_name)
        except OSError:
            return None

    def capture_orphan_runtime(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
        orphans: tuple[PackageEpochRuntimeLeaseV1, ...],
    ) -> _OrphanReviewT:
        """Join under the caller's original registry-before-GC scope; no write authority."""
        product.assert_root_gc_authority_current()
        attempts = self.inspect_inventory_under_guard(product)
        attempt = next((item for item in attempts if item.attempt_id == attempt_id), None)
        journal = self.receipt_journal(product)
        with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            receipts = journal.records(directory_fd=root)
        fingerprint = None if attempt is None else attempt.launch_receipt_fingerprint
        receipt = first_receipt_record(receipts, fingerprint)
        runtime_id = None if receipt is None else receipt.receipt.policy.product_runtime_id
        matching = (
            ()
            if runtime_id is None
            else tuple(item for item in orphans if item.runtime_id == runtime_id)
        )
        fence = product.epoch_runtime.cutover_result.fence
        if fence is None:
            raise ValueError("Windows Worker Product fence is unavailable")
        product.assert_root_gc_authority_current()
        review_type = cast(Callable[..., _OrphanReviewT], self.orphan_review_type())
        return review_type(
            attempt_id=attempt_id,
            attempt=attempt,
            receipt_record=receipt,
            orphan_leases=matching,
            runtime_epoch=fence.epoch,
            store_root_identity=fence.fenced_root_identity,
            native_job_absent=(
                None
                if attempt is None or attempt.native_job_name is None
                else observe_windows_worker_job_absent(attempt.native_job_name)
            ),
        )

    def review_orphan(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        attempt_id: str,
    ) -> _OrphanReviewT:
        if not is_windows_product(product, self.product_id, os.name) or not is_attempt_id(
            attempt_id
        ):
            raise ValueError("Windows Worker orphan review requires an exact Product")
        registry = product.epoch_runtime.registry
        orphans = registry.review_orphans(store_id=registry.store_id)
        with product.gc_gate.read_guard():
            return self.capture_orphan_runtime(
                product, attempt_id=attempt_id, orphans=orphans
            )

    def repair_clean_exit_orphan(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        expected_review: _OrphanReviewT,
    ) -> PackageEpochRuntimeLeaseV1:
        if (
            not is_windows_product(product, self.product_id, os.name)
            or type(expected_review) is not self.orphan_review_type()
        ):
            raise ValueError("Windows Worker clean-exit repair requires exact Product proof")
        if not expected_review.clean_exit_repair_candidate:
            raise ValueError("Windows Worker clean-exit repair is unproven")
        [expected_lease] = expected_review.orphan_leases
        registry = product.epoch_runtime.registry

        @contextmanager
        def validate_while_locked(
            lease: PackageEpochRuntimeLeaseV1,
        ) -> Iterator[None]:
            if lease != expected_lease:
                raise ValueError("Windows Worker orphan lease changed")
            with product.gc_gate.guard(require_write=True):
                current = self.capture_orphan_runtime(
                    product, attempt_id=expected_review.attempt_id, orphans=(lease,)
                )
                if current != expected_review:
                    raise ValueError("Windows Worker clean-exit review is stale")
                if not current.clean_exit_repair_candidate:
                    raise ValueError("Windows Worker clean-exit repair is unproven")
                yield
                product.assert_root_gc_authority_current()

        registry.repair_orphan(
            expected_lease.lease_id, validation_guard=validate_while_locked
        )
        return expected_lease

    def inspect_inventory(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> tuple[_AttemptT, ...]:
        """Join all observed attempt IDs under one no-create Product GC read guard."""
        self._require_product(
            product, "Windows Worker recovery inventory requires a Product owner"
        )
        with product.gc_gate.read_guard():
            return self.inspect_inventory_under_guard(product)

    def inspect_payloads(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> tuple[_AttemptFact, ...]:
        """Read the stage inventory within the read-only Product history scope."""
        return read_windows_product_worker_attempts(
            product,
            product_id=self.product_id,
            unavailable="Windows Worker payload inventory requires a Product owner",
            inspect_attempts=self.inspect_payload_stages,
        )

    def inspect_retirements(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> frozenset[str]:
        return self.retirement_proofs().complete.inspect_attempt_ids(product)

    def inspect_inventory_under_guard(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        native_attempts: tuple[WindowsWorkerProvisioningAttemptV1, ...] | None = None,
    ) -> tuple[_AttemptT, ...]:
        """Reuse one already-held Product GC gate for a pre-effect admission check."""
        self._require_product(
            product,
            "Windows Worker recovery inventory requires a Product owner",
            check_product=False,
        )
        product.assert_root_gc_authority_current()
        retirement_attempts = self.inspect_retirements(product)
        payloads = {item.attempt_id: item for item in self.inspect_payloads(product)}
        intents = {item.attempt_id: item for item in self.intent_records.inspect_under_guard(product)}
        native_source = self.inspect_native(product) if native_attempts is None else native_attempts
        attempts = project_windows_recovery_attempts(
            payloads,
            intents,
            {item.attempt_id: item for item in native_source},
            {item.attempt_id: item for item in self._inspect_supervisor(product)},
            retirement_attempts,
            record_type=self.admission.attempt_type,
        )
        product.assert_root_gc_authority_current()
        return attempts

    def current_after_retirements(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        inventory: tuple[_AttemptT, ...],
        *,
        attempt_id: str | None,
    ) -> tuple[_AttemptT, ...]:
        """Verify completed retirements before treating an attempt as historical."""
        product.assert_root_gc_authority_current()
        proofs = self.retirement_proofs()
        current: list[_AttemptT] = []
        for attempt in inventory:
            if attempt.attempt_id == attempt_id:
                current.append(attempt)
                continue
            try:
                proofs.require_completed(product, attempt)
            except (OSError, RuntimeError, ValueError) as exc:
                raise self.admission.error_type(self.admission.required_code) from exc
        product.assert_root_gc_authority_current()
        return tuple(current)

    def inspect_native(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> tuple[WindowsWorkerProvisioningAttemptV1, ...]:
        return read_windows_product_worker_attempts(
            product,
            product_id=self.product_id,
            unavailable="Windows Worker Product recovery inventory is unavailable",
            inspect_attempts=inspect_windows_worker_provisioning_attempts,
        )

    def _inspect_supervisor(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> tuple[WorkerAttemptRecordV1, ...]:
        return self.supervisor(product).inspect_records()

    def inspect_references(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> tuple[_ReferenceFactT, ...]:
        """Project every durable launch intent with its retained Product receipt.

        Partial stages without an intent remain recovery debts, not references.
        An observed native or Supervisor effect without an intent refuses the whole
        projection. No runtime quiescence or state mutation is needed for this read.
        """
        self._require_product(
            product, "Windows Worker attempt references require a Product owner"
        )
        with product.gc_gate.read_guard():
            return self.inspect_references_under_guard(product)

    def inspect_references_under_guard(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> tuple[_ReferenceFactT, ...]:
        product.assert_root_gc_authority_current()
        attempts = self.inspect_inventory_under_guard(product)
        with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            receipts = self.receipt_journal(product).records(directory_fd=root)
        references = project_windows_worker_attempt_references(
            attempts,
            receipts,
            reference_type=self.reference_type,
            product_id=self.product_id,
            error_type=self.admission.error_type,
            error_prefix=self.error_prefix + "_attempt_reference_",
        )
        product.assert_root_gc_authority_current()
        return references

    def inspect_gc_observations(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> tuple[_ObservationT, ...]:
        """Join retained launch references to active GC reservations under one gate."""
        self._require_product(
            product, "Windows Worker GC observations require a Product owner"
        )
        with product.gc_gate.read_snapshot_guard() as gc_snapshot:
            reservations = gc_revision_refs(gc_snapshot)
            references = self.inspect_references_under_guard(product)
            return tuple(
                self.observation_type(
                    attempt_reference=reference,
                    active_gc_reservation_count=len(reservations),
                    gc_reservation_revision=gc_snapshot.journal_revision,
                    matching_revision_refs=matching_attempt_gc_refs(reference, reservations),
                    worker_backup_references=self.observe_backup(
                        product, attempt_id=reference.attempt_id
                    ),
                )
                for reference in references
            )

    def inspect_offline(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> _SnapshotT:
        """Hold Package runtime quiescence while joining every Product attempt."""
        self._require_product(
            product, "Windows Worker offline recovery requires a Product owner"
        )
        with windows_fenced_runtime_quiescence(
            product.epoch_runtime,
            active_error=self.admission.error_type,
            active_message=self.error_prefix + "_offline_recovery_runtime_active",
        ) as (registry, quiescence):
            with product.gc_gate.read_snapshot_guard() as gc_snapshot:
                return self.inspect_offline_under_guard(
                    product,
                    store_id=registry.store_id,
                    lease_owner_revision=quiescence.owner_revision,
                    gc_snapshot=gc_snapshot,
                )

    def inspect_offline_under_guard(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        store_id: str,
        lease_owner_revision: int,
        gc_snapshot: PluginPackageGcReservationSnapshotV1,
    ) -> _SnapshotT:
        """Join semantic histories under an already held Product quiescence/gate."""
        product.assert_root_gc_authority_current()
        native_provisioning_attempts = self.inspect_native(product)
        attempts = self.inspect_inventory_under_guard(product, native_attempts=native_provisioning_attempts)
        launch_intents = self.intent_records.inspect_under_guard(product)
        with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            opt_in_decisions = self.opt_in_journal(product).history_read_only(directory_fd=root)
            receipt_records = self.receipt_journal(product).records(directory_fd=root)
        supervisor_records = self.supervisor(product).inspect_records()
        activation_journal = self.activation(product)
        activation_owner_present, activation_state_records = (
            activation_journal.records_with_presence_read_only()
        )
        activation_state = (
            None if not activation_state_records else activation_state_records[-1].document
        )
        retained_activation_attempts = project_retained_attempts(
            activation_state_records, record_type=self.retained_type
        )
        native_job_absence = tuple(
            (
                attempt.attempt_id,
                self.observe_job_absence(attempt.native_job_name),
            )
            for attempt in attempts
        )
        worker_backup_observations = tuple(
            self.observe_backup(product, attempt_id=attempt.attempt_id) for attempt in attempts
        )
        product.assert_root_gc_authority_current()
        return self.snapshot_type(
            store_id=store_id,
            lease_owner_revision=lease_owner_revision,
            attempts=attempts,
            opt_in_decisions=opt_in_decisions,
            receipt_records=receipt_records,
            supervisor_records=supervisor_records,
            activation_state_owner_present=activation_owner_present,
            activation_state_revision=(
                0
                if activation_state is None
                else cast(int, activation_state["stateRevision"])
            ),
            retained_activation_attempts=retained_activation_attempts,
            native_job_absence=native_job_absence,
            gc_reservation_revision=gc_snapshot.journal_revision,
            gc_revision_refs=gc_revision_refs(gc_snapshot),
            worker_backup_observations=worker_backup_observations,
            activation_state_records=activation_state_records,
            launch_intents=launch_intents,
            native_provisioning_attempts=native_provisioning_attempts,
        )


def find_windows_product_worker_attempt_under_guard(
    histories: WindowsProductWorkerHistoryJournals,
    product: WindowsLocalWheelProductSessionOwner,
    attempt_id: str,
) -> WindowsRecoveryAttemptV1 | None:
    return find_unique_worker_attempt(
        histories.inspect_inventory_under_guard(product), attempt_id
    )


class WindowsProductWorkerGcHistoryAuthority:
    """Prove Windows Product Worker settlement under the caller's read locks."""

    _journals: WindowsProductWorkerHistoryJournals
    _invalid_product: str

    def __init__(self, product: WindowsLocalWheelProductSessionOwner) -> None:
        if not is_windows_product(product, self._journals.product_id, os.name):
            raise ValueError(self._invalid_product)
        self._product = product

    @property
    def product_owner(self) -> WindowsLocalWheelProductSessionOwner:
        return self._product

    def require_settled(
        self,
        *,
        observed_names: tuple[str, ...],
        allow_preparation_stage: bool = False,
        allow_checkpoint_stage: bool = False,
        allow_base_stage: bool = False,
    ) -> None:
        """Verify retained attempts and the directory inventory without writing."""
        product = self._product
        journals = self._journals
        if type(observed_names) is not tuple or any(
            type(name) is not str for name in observed_names
        ):
            raise ValueError("Windows Worker GC inventory is invalid")
        product.assert_root_gc_authority_current()
        with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            if set(windows_listdir_at(root)) != set(observed_names):
                raise ValueError("Windows Worker GC inventory changed")
            windows_worker_history_names().require_known(observed_names)
            if (
                (
                    WINDOWS_WORKER_HISTORY_PREPARATION_NAME + ".stage" in observed_names
                    and not allow_preparation_stage
                )
                or (
                    WINDOWS_WORKER_HISTORY_CHECKPOINT_NAME + ".stage" in observed_names
                    and not allow_checkpoint_stage
                )
                or (
                    not allow_base_stage
                    and WINDOWS_WORKER_BASE_STAGE_NAMES.intersection(observed_names)
                )
            ):
                raise ValueError("Windows Worker history preparation remains staged")

            inventory = journals.inspect_inventory_under_guard(product)
            if journals.current_after_retirements(product, inventory, attempt_id=None):
                raise ValueError("Windows Worker GC attempt is unsettled")

            receipts = journals.receipt_journal(product).records(directory_fd=root)
            opt_in_decisions = journals.opt_in_journal(product).history_read_only(directory_fd=root)
            opt_in_by_digest = {
                decision.decision_digest: decision for decision in opt_in_decisions
            }
            if any(
                (decision := opt_in_by_digest.get(record.opt_in_decision_digest)) is None
                or decision.action != "allow"
                or decision.plugin_id != record.receipt.policy.plugin_id
                for record in receipts
            ):
                raise ValueError("Windows Worker GC opt-in history is incomplete")
            receipt_fingerprints = {record.receipt.fingerprint for record in receipts}
            if any(
                attempt.launch_receipt_fingerprint is not None
                and attempt.launch_receipt_fingerprint not in receipt_fingerprints
                for attempt in inventory
            ):
                raise ValueError("Windows Worker GC receipt history is incomplete")
            if any(name.startswith("worker-activation-state") for name in observed_names):
                journal = journals.activation(product)
                require_windows_worker_c5_gc_history(
                    journal.load(),
                    journal.retained_attempts_read_only(),
                    inventory,
                    {
                        record.receipt.fingerprint: (
                            record.receipt.policy.fingerprint,
                            record.receipt.policy.owner_selection_generation,
                        )
                        for record in receipts
                    },
                    {
                        attempt.attempt_id: journals.observe_job_absence(attempt.native_job_name)
                        for attempt in inventory
                    },
                )
            if set(windows_listdir_at(root)) != set(observed_names):
                raise ValueError("Windows Worker GC inventory changed")
        product.assert_root_gc_authority_current()


class _WindowsRetirementProof(Protocol):
    def require_completed(
        self, product: WindowsLocalWheelProductSessionOwner, attempt: WindowsRecoveryAttemptV1
    ) -> None: ...


class _CompleteWindowsRetirement(_WindowsRetirementProof, Protocol):
    def inspect_attempt_ids(
        self, product: WindowsLocalWheelProductSessionOwner
    ) -> frozenset[str]: ...


class WindowsWorkerRetirementProofs(NamedTuple):
    partial: _WindowsRetirementProof
    crash: _WindowsRetirementProof
    unlaunched: _WindowsRetirementProof
    complete: _CompleteWindowsRetirement

    def require_completed(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        attempt: WindowsRecoveryAttemptV1,
    ) -> None:
        if (
            attempt.launch_request_fingerprint is None
            and attempt.native_phase is None
            and attempt.supervisor_phase is None
        ):
            proof = self.partial
        elif (
            attempt.native_phase == "settled"
            and attempt.supervisor_phase in {None, "process_settled"}
            and _valid_crash_effect_history(attempt, settled=True)
        ):
            proof = self.crash
        elif attempt.native_phase == "settled" and attempt.supervisor_phase is None:
            proof = self.unlaunched
        else:
            proof = self.complete
        proof.require_completed(product, attempt)


_FullReviewT = TypeVar(
    "_FullReviewT", bound=_WindowsCompleteStageReviewMethods, covariant=True
)
_PartialReviewT = TypeVar("_PartialReviewT", bound=_WindowsPartialStageReviewMethods)
_ReservedReviewT = TypeVar("_ReservedReviewT", bound=_WindowsReservedStageReviewMethods)


_StageReviewT = TypeVar("_StageReviewT", covariant=True)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._windows_worker_recovery"
)
