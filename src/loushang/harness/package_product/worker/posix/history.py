"""Complete Linux Worker history proof under existing Product/GC/root custody.

All storage, replay, native observation and cleanup remain with existing owners.
Bindings carry actual owners, lazy constructors and Product values, not stages.
"""

from __future__ import annotations

import os as os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from typing import Generic, Literal, TypeVar, cast

from loushang.harness.journal._rooted_io import RootedFile, RootedFileIO
from loushang.harness.package_product.private_data.coding_topology import (
    observe_coding_worker_backup_references_under_gc_guard,
)
from loushang.harness.package_product.private_data.topology import (
    CodingWorkerBackupReferenceObservationV1,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.worker.history.access import (
    PosixProductWorkerHistoryAccess,
    _CodingReceiptHistory,
    is_exact_posix_worker_history_product,
    open_posix_product_worker_receipt_history,
)
from loushang.harness.package_product.worker.history.posix_proof import (
    _PUBLIC_ATTEMPT,
    HistoryProofBindings,
    PosixProductWorkerGcHistoryAuthority,
    ReviewT,
    _read_checkpoints,
    read_product_worker_history_checkpoints,
    review_history,
    review_history_under_guard,
)
from loushang.harness.package_product.worker.posix.snapshots import (
    _CODING_POSIX_WORKER_SNAPSHOTS,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationSnapshotV1,
)
from loushang.harness.plugin_management.records import (
    PluginPackageRevisionRefV1 as PluginPackageRevisionRefV1,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.packages.plugin_lifecycle.lease_registry import (
    PackageEpochRuntimeLeaseRegistry,
    PackageEpochRuntimeQuiescenceV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.gated_start import (
    worker_native_group_status_after_restart as worker_native_group_status_after_restart,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._activation_store import (
    CodingProductWorkerActivationStateJournal,
)
from loushang.harness.worker.history._anchor import CodingWorkerCheckpointAnchorV1
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._checkpoint import (
    CodingWorkerHistoryCheckpointError as CodingWorkerHistoryCheckpointError,
)
from loushang.harness.worker.history._checkpoint import (
    CodingWorkerHistoryCheckpointV1 as CodingWorkerHistoryCheckpointV1,
)
from loushang.harness.worker.history._checkpoint_commands import (
    CheckpointCommands,
    _BackupRevision,
)
from loushang.harness.worker.history._checkpoint_history import (
    _CODING_CHECKPOINT_HISTORY,
    _AnchorT,
    _CheckpointT,
)
from loushang.harness.worker.history._cutover import (
    CodingWorkerProductCutoverIndexV2,
    _IndexMethods,
)
from loushang.harness.worker.history._no_effect import (
    _NoEffectArchiveMethods,
    _NoEffectProofMethods,
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
)
from loushang.harness.worker.history._opt_in import CurrentOptIn as CurrentOptIn
from loushang.harness.worker.history._opt_in_store import (
    CodingWorkerOptInJournal,
)
from loushang.harness.worker.history._preparation import (
    CodingWorkerV2PreparationIntent,
    _PreparationIntentMethods,
)
from loushang.harness.worker.history._prepared import (
    CodingWorkerPreparedProductCutoverV2,
    _PreparedMethods,
)
from loushang.harness.worker.history._publication import HistoryPublication
from loushang.harness.worker.history._read_v2 import _CODING_HISTORY_READER
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._retention import (
    AttemptReference,
    RetentionReviewMethods,
    _AttemptReferenceFields,
    registered_repair_matches_no_effect_closure,
)
from loushang.harness.worker.history._retention import GroupStatus as GatedGroupStatus
from loushang.harness.worker.history._snapshot import (
    CODING_WORKER_HISTORY_STREAM_STEMS,
    CodingWorkerHistoryStreamSnapshotV1,
)
from loushang.harness.worker.history._snapshot_io import (
    SnapshotHistory as SnapshotHistory,
)
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1,
    GatedRecoveryReviewMethods,
)
from loushang.harness.worker.history._v2_names import (
    DELETION_LEDGER_NAME,
    PREPARATION_INTENT_NAME,
)
from loushang.harness.worker.payload._repair import repair_record_digest

_PreparedT = TypeVar("_PreparedT", bound=_PreparedMethods)


def valid_history_cutoffs(cutoffs: object) -> bool:
    return (
        type(cutoffs) is tuple
        and len(cutoffs) == len(CODING_WORKER_HISTORY_STREAM_STEMS)
        and all(type(item) is int and item >= 1 for item in cutoffs[:4])
        and type(cutoffs[4]) is int
        and cutoffs[4] >= 0
    )


def prepare_history_cutover_under_guard(
    bindings: HistoryProofBindings[ReviewT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    prepared_type: type[_PreparedT],
    error_type: type[Exception],
    first_retained_generations: tuple[int, ...],
    active_runtime_lease_ids: tuple[str, ...],
    gc_snapshot: PluginPackageGcReservationSnapshotV1,
) -> _PreparedT:
    """Join existing Product proof owners under caller-held runtime/GC custody."""
    if (
        type(product) is not PosixLocalWheelProductSessionOwner
        or product.policy.product_id != bindings.product_id
        or not valid_history_cutoffs(first_retained_generations)
    ):
        raise ValueError(
            f"{bindings.product_label} Worker V2 preflight requires its Product and cutoffs"
        )
    checkpoints = _read_checkpoints(bindings, product)
    if not checkpoints:
        raise error_type("coding_worker_v2_checkpoint_absent")
    checkpoint = checkpoints[-1]
    attempt_ids = tuple(
        sorted(
            {attempt_id for item in checkpoints for attempt_id in item.new_attempt_ids}
        )
    )
    if not attempt_ids:
        raise error_type("coding_worker_v2_attempt_closure_absent")
    no_effect_reviews: list[RetentionReviewMethods[AttemptReference]] = []
    for attempt_id in attempt_ids:
        review = cast(
            RetentionReviewMethods[AttemptReference],
            review_history_under_guard(
                bindings,
                product,
                attempt_id=attempt_id,
                active_runtime_lease_ids=active_runtime_lease_ids,
                gc_snapshot=gc_snapshot,
            ),
        )
        if (
            review.missing_proofs
            or review.history_stream_snapshots != checkpoint.stream_snapshots
            or review.gc_reservation_revision != checkpoint.gc_reservation_revision
            or review.worker_backup_references is None
            or cast(_BackupRevision, review.worker_backup_references).owner_revision
            != checkpoint.backup_topology_revision
        ):
            raise error_type("coding_worker_v2_product_closure_unproven")
        if review.no_effect_closure:
            no_effect_reviews.append(review)
    histories = bindings.snapshots.read_product_histories(product)
    no_effect_archive = None
    if no_effect_reviews:
        opt_in_projection = bindings.open_opt_in_journal(product).retention_projection_under_gc_guard()
        decisions = {
            item.decision_digest: item for item in opt_in_projection.reference_decisions
        }
        proofs: list[_NoEffectProofMethods] = []
        with product.pinned_state_root_gc_read() as root_fd:
            for review in no_effect_reviews:
                gate = review.gate_record
                receipt = review.receipt_record
                activation = tuple(
                    item
                    for item in review.retained_activation_references
                    if item.attempt_id == review.attempt_id
                )
                intent = bindings.registered.read(root_fd, review.attempt_id)
                if (
                    gate is None
                    or receipt is None
                    or len(activation) != 1
                    or intent is None
                    or not review.registered_repair_reference_verified
                    or not registered_repair_matches_no_effect_closure(
                        intent,
                        product_id=bindings.product_id,
                        gate=gate,
                        receipt=receipt,
                        activation=activation[0],
                        supervisor=review.attempt_record,
                    )
                ):
                    raise error_type("coding_worker_v2_no_effect_archive_unproven")
                allow = decisions.get(receipt.opt_in_decision_digest)
                if allow is None:
                    raise error_type("coding_worker_v2_no_effect_archive_unproven")
                proofs.append(
                    cast(
                        Callable[..., _NoEffectProofMethods],
                        prepared_type._index_type._archive_type._proof_type,
                    )(
                        gate=gate,
                        receipt=receipt,
                        activation=activation[0],
                        historical_allow=allow,
                        repair_intent_digest=repair_record_digest(intent.to_dict()),
                    )
                )
        no_effect_archive = cast(
            Callable[..., _NoEffectArchiveMethods], prepared_type._index_type._archive_type
        )(
            scope_id=checkpoint.scope_id,
            store_id=checkpoint.store_id,
            checkpoint_digest=checkpoint.record_digest,
            proofs=tuple(sorted(proofs, key=lambda item: item.attempt_id)),
        )
    preview_type = prepared_type._index_type._stream_type._preview_type
    anchor = preview_type._anchor_type.create(
        scope_id=checkpoint.scope_id,
        store_id=checkpoint.store_id,
        latest_revision=checkpoint.journal_revision,
        latest_digest=checkpoint.record_digest,
    )
    return prepared_type.from_v1_histories(
        checkpoints=checkpoints,
        anchor=anchor,
        histories=histories,
        first_retained_generations=first_retained_generations,
        no_effect_archive=no_effect_archive,
    )


@contextmanager
def _product_history_write_guard(
    product: PosixLocalWheelProductSessionOwner,
    *,
    offline_error: type[RuntimeError] | None = None,
) -> Iterator[tuple[PackageEpochRuntimeLeaseRegistry, PackageEpochRuntimeQuiescenceV1]]:
    registry = product.epoch_runtime.registry
    with registry.exclusive_runtime_quiescence(store_id=registry.store_id) as quiet:
        if offline_error is not None and quiet.active_runtime_lease_ids:
            raise offline_error("coding_worker_v2_runtime_active")
        with product.gc_gate.guard(require_write=True):
            yield registry, quiet


@contextmanager
def _bound_product_history_write(
    product: PosixLocalWheelProductSessionOwner, name: str
) -> Iterator[RootedFile]:
    product.assert_root_gc_authority_current()
    with product.pinned_state_root_gc_read() as root_fd:
        with RootedFileIO(product.state_root, root_fd) as file_io:
            with file_io.bind(product.state_root / name, durable=True) as rooted:
                yield rooted
    product.assert_root_gc_authority_current()


@dataclass(frozen=True, slots=True)
class PosixProductHistoryCutover(Generic[ReviewT, _PreparedT]):
    """Run the existing V1-to-V2 operations inside native Product custody."""

    product_id: str
    product_label: str
    bindings_for_product: Callable[[], HistoryProofBindings[ReviewT]]
    prepared_type: type[_PreparedT]
    preflight_error_type: type[Exception]
    publication: HistoryPublication

    def _require_product(
        self,
        product: PosixLocalWheelProductSessionOwner,
        message: str,
        *,
        linux_only: bool = False,
    ) -> None:
        if not is_exact_posix_worker_history_product(
            product, product_id=self.product_id, linux_only=linux_only
        ):
            raise ValueError(f"{self.product_label} Worker V2 {message}")

    def _capture_under_guard(
        self,
        bindings: HistoryProofBindings[ReviewT],
        product: PosixLocalWheelProductSessionOwner,
        first_retained_generations: tuple[int, ...],
        quiet: PackageEpochRuntimeQuiescenceV1,
    ) -> _PreparedT:
        return prepare_history_cutover_under_guard(
            bindings,
            product,
            prepared_type=self.prepared_type,
            error_type=self.preflight_error_type,
            first_retained_generations=first_retained_generations,
            active_runtime_lease_ids=quiet.active_runtime_lease_ids,
            gc_snapshot=product.gc_gate.snapshot(),
        )

    def prepare(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        first_retained_generations: tuple[int, ...],
    ) -> _PreparedT:
        """Reopen Product references and V1 bytes under one custody period."""
        self._require_product(product, "preflight requires its Product and cutoffs")
        bindings = self.bindings_for_product()
        with _product_history_write_guard(product) as (_, quiet):
            return self._capture_under_guard(
                bindings, product, first_retained_generations, quiet
            )

    def stage(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        first_retained_generations: tuple[int, ...],
    ) -> _PreparationIntentMethods:
        self._require_product(product, "staging requires its Product")
        bindings = self.bindings_for_product()
        with _product_history_write_guard(product) as (_, quiet):
            prepared = self._capture_under_guard(
                bindings, product, first_retained_generations, quiet
            )
            with _bound_product_history_write(
                product, PREPARATION_INTENT_NAME
            ) as rooted:
                return self.publication.reader.preparation.stage(rooted, prepared=prepared)

    def rollback(self, product: PosixLocalWheelProductSessionOwner) -> bool:
        """Remove only matching staged bytes while V1 still owns all history."""
        self._require_product(product, "rollback requires its Product")
        with _product_history_write_guard(product):
            with _bound_product_history_write(
                product, PREPARATION_INTENT_NAME
            ) as rooted:
                return self.publication.reader.preparation.rollback(rooted)

    def commit(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        error_type: type[RuntimeError],
        first_retained_generations: tuple[int, ...],
    ) -> _IndexMethods:
        message = "owner commit requires its Product and cutoffs"
        self._require_product(product, message)
        if not valid_history_cutoffs(first_retained_generations):
            raise ValueError(f"{self.product_label} Worker V2 {message}")
        bindings = self.bindings_for_product()
        with _product_history_write_guard(product) as (_, quiet):
            with _bound_product_history_write(
                product, PREPARATION_INTENT_NAME
            ) as rooted:
                prepared = self.publication.reader.preparation.read(rooted)
                if prepared is None:
                    raise error_type("coding_worker_v2_preparation_absent")
                cutoffs = tuple(
                    stream.first_retained_generation for stream in prepared.streams
                )
                if cutoffs != first_retained_generations:
                    raise error_type("coding_worker_v2_cutoffs_changed")
                if self.publication.owner_bytes(rooted) is None:
                    current = self._capture_under_guard(
                        bindings, product, first_retained_generations, quiet
                    )
                    if current != prepared:
                        raise error_type("coding_worker_v2_preparation_stale")
                return self.publication.commit_under_guard(
                    rooted, prepared=prepared, error_type=error_type
                )

    def retire(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        error_type: type[RuntimeError],
    ) -> bool:
        self._require_product(
            product, "retirement requires its Linux Product", linux_only=True
        )
        with _product_history_write_guard(product, offline_error=error_type):
            with _bound_product_history_write(product, DELETION_LEDGER_NAME) as rooted:
                return self.publication.retire_under_guard(rooted, error_type=error_type)

    def seal(
        self,
        product: PosixLocalWheelProductSessionOwner,
        *,
        error_type: type[RuntimeError],
    ) -> tuple[int, ...]:
        self._require_product(
            product, "sealing requires its Linux Product", linux_only=True
        )
        bindings = self.bindings_for_product()
        with _product_history_write_guard(product, offline_error=error_type):
            product.assert_root_gc_authority_current()
            checkpoints = _read_checkpoints(bindings, product)
            snapshot = None if not checkpoints else checkpoints[-1].stream_snapshots[4]
            empty = bool(
                snapshot is not None
                and snapshot.stem == "worker-supervisor"
                and snapshot.total_revision == 0
                and snapshot.active_generation == 0
                and snapshot.segment_byte_counts == (0,)
                and snapshot.segment_digests == (sha256(b"").hexdigest(),)
            )
            return HistoryPublication.seal_v1(
                PosixProductWorkerHistoryAccess(product),
                empty_supervisor_checkpointed=empty,
                error_type=error_type,
            )

_CutoverIntentT = TypeVar("_CutoverIntentT", bound=_PreparationIntentMethods)
_CutoverIndexT = TypeVar("_CutoverIndexT", bound=_IndexMethods)


@dataclass(frozen=True, slots=True)
class PosixProductHistoryCommands(
    PosixProductHistoryCutover[ReviewT, _PreparedT],
    Generic[ReviewT, _PreparedT, _CutoverIntentT, _CutoverIndexT],
):
    """Bind the product's command errors without changing the cutover custody."""

    commit_error_type: type[RuntimeError]
    retirement_error_type: type[RuntimeError]
    seal_error_type: type[RuntimeError]

    def stage_under_guard(self, rooted: RootedFile, *, prepared: _PreparedT) -> _CutoverIntentT:
        """Durably stage exact bytes; retries complete only the same intent."""
        return cast(_CutoverIntentT, self.publication.reader.preparation.stage(rooted, prepared=prepared))

    def read_under_guard(self, rooted: RootedFile) -> _PreparedT | None:
        """Verify staged bytes without granting Product owner authority."""
        return cast("_PreparedT | None", self.publication.reader.preparation.read(rooted))

    def rollback_under_guard(self, rooted: RootedFile) -> bool:
        """Remove intent-owned bytes while V1 owns all history."""
        return self.publication.reader.preparation.rollback(rooted)

    def commit_under_guard(self, rooted: RootedFile, *, prepared: _PreparedT) -> _CutoverIndexT:
        """Publish one durable owner; retry only the exact same owner."""
        return cast(
            _CutoverIndexT,
            self.publication.commit_under_guard(rooted, prepared=prepared, error_type=self.commit_error_type),
        )

    def retire_under_guard(self, rooted: RootedFile) -> bool:
        """Write exact deletion debt before unlinking retired source bytes."""
        return self.publication.retire_under_guard(rooted, error_type=self.retirement_error_type)

    def stage(
        self, product: PosixLocalWheelProductSessionOwner, *,
        first_retained_generations: tuple[int, ...],
    ) -> _CutoverIntentT:
        """Stage exact preparation under runtime and GC custody."""
        return cast(
            _CutoverIntentT,
            super(PosixProductHistoryCommands, self).stage(
                product, first_retained_generations=first_retained_generations,
            ),
        )

    def commit_owner(
        self, product: PosixLocalWheelProductSessionOwner, *,
        first_retained_generations: tuple[int, ...],
    ) -> _CutoverIndexT:
        """Reprove staged Product facts under custody, then publish one owner."""
        return cast(
            _CutoverIndexT, self.commit(
                product, error_type=self.commit_error_type,
                first_retained_generations=first_retained_generations,
            ),
        )

    def retire_history(self, product: PosixLocalWheelProductSessionOwner) -> bool:
        """Retire owner-authorized bytes under runtime and GC custody."""
        return self.retire(product, error_type=self.retirement_error_type)

    def seal_history(self, product: PosixLocalWheelProductSessionOwner) -> tuple[int, ...]:
        """Seal V1 streams and return their minimal first-retained cutoffs."""
        return self.seal(product, error_type=self.seal_error_type)


@dataclass(frozen=True, slots=True)
class PosixProductWorkerCheckpoints(Generic[ReviewT, _CheckpointT, _AnchorT]):
    """Use one checkpoint codec for the Product reader, writer and writer fence."""

    product_id: str
    product_label: str
    bindings_for_product: Callable[[], HistoryProofBindings[ReviewT]]
    commands: Callable[[], CheckpointCommands[_CheckpointT, _AnchorT]]
    closure_error: type[RuntimeError]

    def read(
        self, product: PosixLocalWheelProductSessionOwner
    ) -> tuple[_CheckpointT, ...]:
        """Strictly replay checkpoints without granting pruning authority."""
        return read_product_worker_history_checkpoints(
            product, commands=self.commands,
            product_id=self.product_id, product_label=self.product_label,
        )

    def read_writer_fence(
        self, rooted: RootedFile, *, scope_id: str, store_id: str
    ) -> tuple[_CheckpointT, ...]:
        """Read the anchored tip under the caller's GC write gate without repair."""
        return self.commands().read_writer_fence(rooted, scope_id=scope_id, store_id=store_id)

    def publish(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _CheckpointT:
        """Publish a closed Product snapshot under runtime and GC writer custody."""
        return self._write(product, attempt_id=attempt_id, repair=False)

    def repair(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
    ) -> _CheckpointT:
        """Commit one interrupted append only if its Product inputs still match."""
        return self._write(product, attempt_id=attempt_id, repair=True)

    def _write(
        self, product: PosixLocalWheelProductSessionOwner, *, attempt_id: str, repair: bool
    ) -> _CheckpointT:
        """Publish or finish one exact append under the original Product fence."""
        if (
            not is_exact_posix_worker_history_product(product, product_id=self.product_id)
            or type(attempt_id) is not str
            or _PUBLIC_ATTEMPT.fullmatch(attempt_id) is None
        ):
            label = "checkpoint repair" if repair else "checkpoint"
            raise ValueError(f"{self.product_label} Worker {label} requires one exact attempt")
        bindings = self.bindings_for_product()
        with _product_history_write_guard(product) as (registry, quiet):
            review = cast(
                RetentionReviewMethods,
                review_history_under_guard(
                    bindings,
                    product,
                    attempt_id=attempt_id,
                    active_runtime_lease_ids=quiet.active_runtime_lease_ids,
                    gc_snapshot=product.gc_gate.snapshot(),
                ),
            )
            if review.missing_proofs or (
                not repair
                and (review.receipt_record is None or review.worker_backup_references is None)
            ):
                raise self.closure_error("coding_worker_checkpoint_closure_unproven")
            commands = bindings.checkpoints()
            access = PosixProductWorkerHistoryAccess(product)
            with commands.bound(access) as rooted:
                action = commands.repair if repair else commands.publish
                return action(
                    rooted,
                    access=access,
                    captured_store=registry,
                    attempt_id=attempt_id,
                    review=review,
                )

    def rollback(
        self, product: PosixLocalWheelProductSessionOwner
    ) -> tuple[_CheckpointT, ...]:
        """Discard only bytes after the last committed checkpoint head."""
        if not is_exact_posix_worker_history_product(product, product_id=self.product_id):
            raise ValueError(f"{self.product_label} Worker checkpoint rollback requires its Product")
        bindings = self.bindings_for_product()
        with _product_history_write_guard(product) as (registry, _):
            commands = bindings.checkpoints()
            access = PosixProductWorkerHistoryAccess(product)
            with commands.bound(access) as rooted:
                return commands.rollback(rooted, access=access, captured_store=registry)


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


class CodingWorkerGatedRecoveryError(WorkerOperationError):
    pass


@history_record
class CodingWorkerGatedRecoveryReviewV1(GatedRecoveryReviewMethods):
    gate_record: CodingWorkerStartGateRecordV1 | None
    group_status: GatedGroupStatus


def _checkpoint_commands() -> CheckpointCommands[
    CodingWorkerHistoryCheckpointV1, CodingWorkerCheckpointAnchorV1
]:
    return CheckpointCommands(_CODING_CHECKPOINT_HISTORY, _CODING_POSIX_WORKER_SNAPSHOTS)


def _history_proof_bindings() -> HistoryProofBindings[CodingWorkerHistoryRetentionReviewV1]:
    """Use the original five streams for checkpoint, GC and recovery proofs."""
    from loushang.harness.package_product._coding_worker_installed_native import (
        _PRODUCT_NATIVE_RELEASE,
    )
    from loushang.harness.package_product._coding_worker_native_release import (
        CodingWorkerNativeReleaseError,
    )
    from loushang.harness.package_product.worker.authority.opt_in import (
        CodingWorkerProductOptInOwner,
    )
    from loushang.harness.package_product.worker.posix_history import (
        CodingProductWorkerSupervisorJournal,
        CodingWorkerStartGateJournal,
    )
    from loushang.harness.package_product.worker.recovery.payload_records import (
        _CODING_PAYLOAD_STORAGE,
        CodingWorkerRegisteredPayloadRepairError,
        CodingWorkerRegisteredPayloadRepairIntentV1,
    )

    return HistoryProofBindings(
        product_id="coding",
        product_label="Coding",
        gates=CodingWorkerStartGateJournal,
        supervisor=CodingProductWorkerSupervisorJournal.open_current,
        receipts=partial(
            open_posix_product_worker_receipt_history,
            create=_CodingReceiptHistory,
            product_label="Coding Worker",
        ),
        opt_in_type=CodingWorkerOptInJournal,
        admitted_opt_in=CodingWorkerProductOptInOwner,
        activation_type=CodingProductWorkerActivationStateJournal,
        snapshots=_CODING_POSIX_WORKER_SNAPSHOTS,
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


class CodingPosixWorkerGcHistoryAuthority(PosixProductWorkerGcHistoryAuthority):
    """Join all retained Product attempts under the GC owner's existing guard."""

    _product_id = "coding"
    _invalid_product = "Coding Linux Worker GC requires its Product owner"
    _bindings = staticmethod(_history_proof_bindings)


def review_coding_product_worker_history_retention(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWorkerHistoryRetentionReviewV1:
    """Join fresh Product facts while runtime and GC owner locks are held."""
    return review_history(_history_proof_bindings(), product, attempt_id=attempt_id)


_PRODUCT_CHECKPOINTS = PosixProductWorkerCheckpoints(
    product_id="coding",
    product_label="Coding",
    bindings_for_product=_history_proof_bindings,
    commands=_checkpoint_commands,
    closure_error=CodingWorkerHistoryCheckpointError,
)

read_coding_product_worker_history_checkpoints_under_gc_guard = _PRODUCT_CHECKPOINTS.read
read_coding_worker_checkpoint_writer_fence = _PRODUCT_CHECKPOINTS.read_writer_fence
publish_coding_product_worker_history_checkpoint = _PRODUCT_CHECKPOINTS.publish
repair_coding_product_worker_history_checkpoint_append = _PRODUCT_CHECKPOINTS.repair
rollback_coding_product_worker_history_checkpoint_tail = _PRODUCT_CHECKPOINTS.rollback


class CodingWorkerCutoverPreflightError(WorkerOperationError):
    pass


class CodingWorkerV2OwnerCommitError(WorkerOperationError):
    pass


class CodingWorkerV2RetirementError(WorkerOperationError):
    pass


class CodingWorkerV2SealError(WorkerOperationError):
    pass


_PRODUCT_HISTORY_CUTOVER: PosixProductHistoryCommands[
    CodingWorkerHistoryRetentionReviewV1, CodingWorkerPreparedProductCutoverV2,
    CodingWorkerV2PreparationIntent, CodingWorkerProductCutoverIndexV2,
] = PosixProductHistoryCommands(
    product_id="coding",
    product_label="Coding",
    bindings_for_product=_history_proof_bindings,
    prepared_type=CodingWorkerPreparedProductCutoverV2,
    preflight_error_type=CodingWorkerCutoverPreflightError,
    commit_error_type=CodingWorkerV2OwnerCommitError,
    retirement_error_type=CodingWorkerV2RetirementError,
    seal_error_type=CodingWorkerV2SealError,
    publication=HistoryPublication(_CODING_HISTORY_READER),
)

_history_sdk_exports: set[int] = set()
for _entry, _route in (
    (CodingWorkerAttemptReferenceV1, "history_retention"),
    (CodingWorkerHistoryRetentionReviewV1, "history_retention"),
    (review_coding_product_worker_history_retention, "history_retention"),
):
    _restore_identity(
        _entry, __name__, f"loushang.coding.package_product_worker_{_route}",
        _history_sdk_exports,
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._linux_worker_history"
)
