"""Coding public start-gate bases over the existing Worker identity facts."""

from __future__ import annotations

from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._start_gate import (
    _StartGateBaseMethods,
    _StartGateReplayFields,
)

from .product_worker_start_gate_journal import CodingWorkerStartGateRecordV1


@history_record
class CodingWorkerStartGateReplayV2(_StartGateReplayFields):
    current_records: tuple[CodingWorkerStartGateRecordV1, ...]


@history_record
class CodingWorkerStartGateSemanticBaseV2(_StartGateBaseMethods):
    current_records: tuple[CodingWorkerStartGateRecordV1, ...]

    _record_type = CodingWorkerStartGateRecordV1
    _replay_type = CodingWorkerStartGateReplayV2


CodingWorkerStartGateSemanticBaseV2._wire_schema = (
    CodingWorkerStartGateSemanticBaseV2._make_wire_schema()
)

__all__ = ["CodingWorkerStartGateReplayV2", "CodingWorkerStartGateSemanticBaseV2"]
