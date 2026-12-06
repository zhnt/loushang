"""Durable, default-dark Coding Product decisions for local Worker candidates.

The journal records a per-Plugin operator decision. It grants no Package
selection, activation receipt, native launch, or Capability publication.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal as Literal

from loushang.harness.journal import (
    SORTED_UNICODE_JSONL_FORMAT as SORTED_UNICODE_JSONL_FORMAT,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.worker.history._opt_in import _CODING_OPT_IN_CODEC as _CODEC
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
    CodingWorkerOptInJournalError,
    CodingWorkerOptInRetentionProjectionV1,
)
from loushang.harness.worker.history._opt_in_store import OptInJournal
from loushang.harness.worker.product_facts import CodingWorkerOptInV1

from .product_worker_history_stream_snapshot import _retained_snapshot_reader

_STEM = "worker-opt-in"


class CodingWorkerOptInJournal(
    OptInJournal[
        CodingWorkerOptInDecisionV1,
        CodingWorkerOptInRetentionProjectionV1,
        CodingWorkerOptInV1,
    ]
):
    """Original Code value family over the shared opt-in history mechanism."""

    _record_codec = _CODEC

    def __init__(
        self,
        path: Path,
        *,
        scope_id: str,
        gc_gate: PluginPackageGcReservationJournal,
        store_id: str | None = None,
    ) -> None:
        super().__init__(
            path,
            scope_id=scope_id,
            gc_gate=gc_gate,
            store_id=store_id,
            history_reader=_retained_snapshot_reader(),
            projection_type=CodingWorkerOptInRetentionProjectionV1,
            error_type=CodingWorkerOptInJournalError,
        )


__all__ = [
    "CodingWorkerOptInDecisionV1",
    "CodingWorkerOptInJournal",
    "CodingWorkerOptInJournalError",
    "CodingWorkerOptInRetentionProjectionV1",
]
