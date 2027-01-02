"""Guarded root GC status from one ordered attempt history."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from loushang.harness.plugin_management.package_gc_binding import (
    PluginPackageGcBindingV1,
    PluginPackageGcClaimV1,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcDeletionStartV2,
    PluginPackageGcReservationEventV1,
)
from loushang.harness.plugin_management.package_gc_results import (
    PluginPackageGcAttemptV1,
)
from loushang.harness.plugin_management.package_gc_target import (
    PluginPackageGcTargetError,
    resolve_plugin_package_gc_root_target,
)
from loushang.harness.resources.packages.plugin_lifecycle.committed_sets import (
    PackageCommittedSetRecordV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.store_gc import (
    PackageStoreGcResultV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.store_settlements import (
    PackageStoreSettlementRecordV1,
)
from loushang.harness.sdk_surface import _restore_identity

from .executor import (
    PackageProductGcExecutionError,
    PackageProductRootGcExecutor,
    PackageProductRootGcState,
    PackageProductRootGcStatusV1,
)


@dataclass(frozen=True, slots=True)
class PackageProductRootGcReadModel:
    """Join exact owner evidence without granting a deletion capability."""

    executor: PackageProductRootGcExecutor

    def __post_init__(self) -> None:
        if not isinstance(self.executor, PackageProductRootGcExecutor):
            raise TypeError("Package GC Product executor is required")

    def snapshot(self) -> tuple[PackageProductRootGcStatusV1, ...]:
        owner = self.executor
        with owner.gate.guard():
            reservations = owner.gate.snapshot().active
            attempts = owner.results.records()
            bindings = owner.bindings.records()
            claims = owner.bindings.claims()
            committed_sets = owner.committed_sets.records()
            settlements = owner.root_settlements.records()
            history = _AttemptHistory(attempts, group=len(reservations) > 1)
            return tuple(
                _project_root_gc_status(
                    reservation,
                    start=owner.gate.deletion_start(reservation.reservation_id),
                    history=history,
                    committed_tombstone=owner.committed_sets.is_tombstoned,
                    settlement_tombstone=owner.root_settlements.is_tombstoned,
                    bindings=bindings,
                    claims=claims,
                    committed_sets=committed_sets,
                    settlements=settlements,
                )
                for reservation in reservations
            )


class _AttemptHistory:
    """Preserve journal order and detect shared settlements across all reservations."""

    def __init__(
        self, records: tuple[PluginPackageGcAttemptV1, ...], *, group: bool
    ) -> None:
        self._records = records
        self._groups: dict[str, list[PluginPackageGcAttemptV1]] | None = None
        self._owners: dict[str, str | None] | None = None
        if group:
            self._groups = {}
            self._owners = {}
            for record in records:
                reservation = record.reservation_id
                self._groups.setdefault(reservation, []).append(record)
                settlement = record.settlement_id
                if self._owners.setdefault(settlement, reservation) != reservation:
                    # Multiple owners conflict even when one is the current reservation.
                    self._owners[settlement] = None

    def for_reservation(self, reservation: str) -> Sequence[PluginPackageGcAttemptV1]:
        if self._groups is None:
            return tuple(
                item for item in self._records if item.reservation_id == reservation
            )
        return self._groups.get(reservation, ())

    def has_settlement(self, settlement: str, *, excluding: str | None = None) -> bool:
        if self._owners is None:
            return any(
                item.settlement_id == settlement and item.reservation_id != excluding
                for item in self._records
            )
        return settlement in self._owners and (
            excluding is None or self._owners[settlement] != excluding
        )


def _project_root_gc_status(
    reservation: PluginPackageGcReservationEventV1,
    *,
    start: PluginPackageGcDeletionStartV2 | None,
    history: _AttemptHistory,
    committed_tombstone: Callable[[str], bool],
    settlement_tombstone: Callable[[str], bool],
    bindings: tuple[PluginPackageGcBindingV1, ...],
    claims: tuple[PluginPackageGcClaimV1, ...],
    committed_sets: tuple[PackageCommittedSetRecordV1, ...],
    settlements: tuple[PackageStoreSettlementRecordV1, ...],
) -> PackageProductRootGcStatusV1:
    candidate = reservation.candidate
    if candidate is None:
        raise PackageProductGcExecutionError(
            "Active GC reservation has no candidate",
            code="plugin_package_gc_journal_corrupt",
        )
    owned_attempts = history.for_reservation(reservation.reservation_id)
    latest = owned_attempts[-1] if owned_attempts else None

    def row(
        state: PackageProductRootGcState,
        settlement_id: str | None,
        reason_code: str | None = None,
    ) -> PackageProductRootGcStatusV1:
        return PackageProductRootGcStatusV1(
            reservation=reservation,
            deletion_start=start,
            latest_attempt=latest,
            settlement_id=settlement_id,
            state=state,
            reason_code=reason_code,
        )

    try:
        target = resolve_plugin_package_gc_root_target(
            candidate.package_revision,
            bindings=bindings,
            claims=claims,
            committed_sets=committed_sets,
            settlements=settlements,
        )
    except PluginPackageGcTargetError as exc:
        return row("evidence_conflict", None, exc.code)
    settlement_id = target.settlement_id
    if start is None:
        if owned_attempts or history.has_settlement(settlement_id):
            return row(
                "evidence_conflict",
                settlement_id,
                "plugin_package_gc_result_conflict",
            )
        return row("reserved", settlement_id)
    if (
        start.target_settlement_ids != (settlement_id,)
        or history.has_settlement(settlement_id, excluding=reservation.reservation_id)
        or any(
            item.settlement_id != settlement_id
            or item.deletion_start_operation_id != start.operation_id
            for item in owned_attempts
        )
    ):
        return row(
            "evidence_conflict",
            settlement_id,
            "plugin_package_gc_result_conflict",
        )
    if latest is None:
        return row("deletion_started", settlement_id)
    if latest.disposition != "succeeded":
        return row(latest.disposition, settlement_id, latest.error_code)
    result = latest.store_result
    if result is None or result != PackageStoreGcResultV1.create(
        target.settlement, disposition=result.disposition
    ):
        return row(
            "evidence_conflict",
            settlement_id,
            "plugin_package_gc_result_mismatch",
        )
    root_ref_id = target.settlement.receipt.stable_ref.ref_id
    if not (committed_tombstone(root_ref_id) and settlement_tombstone(root_ref_id)):
        return row(
            "evidence_conflict",
            settlement_id,
            "plugin_package_gc_fence_missing",
        )
    return row("succeeded", settlement_id)


for _export in (PackageProductRootGcReadModel, _project_root_gc_status):
    _restore_identity(
        _export, __name__, "loushang.harness.package_product.product_gc_executor", set()
    )
