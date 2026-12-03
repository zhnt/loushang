"""Open Product-bound Worker journals for ordinary launches and offline recovery."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Self, TypeVar

from loushang.harness.worker._segmented_history import CodingWorkerSegmentedHistoryV1
from loushang.harness.worker.history._activation_store import SegmentedActivationJournal
from loushang.harness.worker.history._read_v2 import RetainedHistoryReader
from loushang.harness.worker.history._rooted_supervisor import RootedSupervisorJournal
from loushang.harness.worker.history._snapshot import _SnapshotMethods
from loushang.harness.worker.history._snapshot_io import SnapshotHistory
from loushang.harness.worker.history._start_gate import _StartGateRecordMethods
from loushang.harness.worker.history._start_gate_store import StartGateHistory

from ._worker_history_access import (
    PosixProductWorkerHistoryAccess,
    posix_worker_activation_journal_path,
)
from .product_local_wheel_runtime import PosixLocalWheelProductSessionOwner

_GateRecordT = TypeVar("_GateRecordT", bound=_StartGateRecordMethods)


class PosixProductStartGateJournal(StartGateHistory[_GateRecordT]):
    """Open the gate and its C5 journal against the same Product state root."""

    _product_id: str
    _product_label: str
    _gate_error: type[RuntimeError]
    _reader_for_product: Callable[[], RetainedHistoryReader]
    _activation_type: Callable[[Path], SegmentedActivationJournal]

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        access = PosixProductWorkerHistoryAccess.require(
            product, product_id=self._product_id, allow_subclasses=True,
            unavailable=f"{self._product_label} Product owner is required",
        )
        self._product = product
        super().__init__(
            access.state_root / "worker-start-gates.jsonl", access=access,
            history_reader=self._reader_for_product(), error_type=self._gate_error,
        )

    def _activation_journal(self) -> SegmentedActivationJournal:
        return self._activation_type(posix_worker_activation_journal_path(self._product))


class PosixProductSupervisorJournal(RootedSupervisorJournal):
    """Bind the Supervisor stream to the selected Product and its retained reader."""

    _product_id: str
    _product_label: str
    _reader_for_product: Callable[[], RetainedHistoryReader]

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        if os.name != "posix":
            raise RuntimeError(f"{self._product_label} Worker POSIX Supervisor journal is unavailable")
        access = PosixProductWorkerHistoryAccess.require(
            product, product_id=self._product_id, allow_subclasses=True, error_type=TypeError,
            unavailable=f"{self._product_label} Worker Product owner is required",
        )
        super().__init__(
            access.state_root / "worker-supervisor.jsonl", access=access,
            history_reader=self._reader_for_product(),
        )

    @classmethod
    def open_current(cls, product: PosixLocalWheelProductSessionOwner) -> Self:
        if not isinstance(product, PosixLocalWheelProductSessionOwner):
            raise TypeError(f"{cls._product_label} Worker Product owner is required")
        product.assert_root_gc_authority_current()
        return cls(product)


_SnapshotT = TypeVar("_SnapshotT", bound=_SnapshotMethods)


@dataclass(frozen=True, slots=True, kw_only=True)
class PosixProductWorkerSnapshots(SnapshotHistory[_SnapshotT]):
    """Read the selected Product's five journals with the same scope check for recovery and cutover."""

    product_id: str
    product_label: str

    def _access(
        self, product: PosixLocalWheelProductSessionOwner, reason: str = "history streams require their Product"
    ) -> PosixProductWorkerHistoryAccess:
        return PosixProductWorkerHistoryAccess.require(
            product, product_id=self.product_id, unavailable=f"{self.product_label} Worker {reason}"
        )

    def read_product_histories(
        self, product: PosixLocalWheelProductSessionOwner
    ) -> tuple[CodingWorkerSegmentedHistoryV1, ...]:
        return self.read_histories(self._access(product))

    def capture_product(
        self, product: PosixLocalWheelProductSessionOwner
    ) -> tuple[_SnapshotT, ...]:
        return self.capture(self._access(product))

    def verify_product_extensions(
        self, product: PosixLocalWheelProductSessionOwner, *,
        previous: tuple[_SnapshotT, ...], current: tuple[_SnapshotT, ...],
    ) -> bool:
        reason = "stream extension requires its Product"
        return self.verify_extensions(
            self._access(product, reason), previous=previous, current=current,
            invalid_streams=f"{self.product_label} Worker {reason}",
        )
