"""Coding-compatible entry point for shared segmented C5 state storage."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from loushang.harness.worker.activation_state_journal import (
    _CODEC as _CODEC,
)
from loushang.harness.worker.activation_state_journal import (
    _FORMAT as _FORMAT,
)
from loushang.harness.worker.history._activation_store import SegmentedActivationJournal

from .product_worker_activation_history import CodingProductWorkerRetainedAttemptV1
from .product_worker_history_stream_snapshot import _retained_snapshot_reader


class CodingProductWorkerActivationStateJournal(SegmentedActivationJournal):
    def __init__(
        self, path: Path, *, scope_id: str | None = None, store_id: str | None = None
    ) -> None:
        super().__init__(
            path, scope_id=scope_id, store_id=store_id, history_reader=_retained_snapshot_reader()
        )

    def retained_attempts_read_only(
        self,
    ) -> tuple[CodingProductWorkerRetainedAttemptV1, ...]:
        return cast(
            tuple[CodingProductWorkerRetainedAttemptV1, ...],
            super().retained_attempts_read_only(),
        )


__all__ = [
    "CodingProductWorkerActivationStateJournal",
    "CodingProductWorkerRetainedAttemptV1",
]
