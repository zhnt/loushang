"""Inert V2 Worker history cutover records; no publication or deletion authority.

The Product cutover index commits all five stream records together. These
types validate candidate bytes only. V1 readers and writers remain authoritative
until all five typed semantic bases and a durable cutover protocol exist.
"""

from __future__ import annotations

from loushang.harness.worker._segmented_history import (
    CodingWorkerSealedSegmentV1 as CodingWorkerSealedSegmentV1,
)
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._cutover import (
    _IndexMethods,
    _StreamCutoverMethods,
)

from .product_worker_activation_base_v2 import CodingWorkerActivationSemanticBaseV2
from .product_worker_history_retirement_preview import (
    CodingWorkerStreamRetirementPreviewV2,
)
from .product_worker_no_effect_archive_v2 import CodingWorkerNoEffectArchiveV2
from .product_worker_opt_in_base_v2 import CodingWorkerOptInSemanticBaseV2
from .product_worker_receipt_base_v2 import CodingWorkerReceiptSemanticBaseV2
from .product_worker_start_gate_base_v2 import CodingWorkerStartGateSemanticBaseV2
from .product_worker_supervisor_base_v2 import CodingWorkerSupervisorSemanticBaseV2


@history_record
class CodingWorkerStreamCutoverV2(_StreamCutoverMethods):
    _activation_type = CodingWorkerActivationSemanticBaseV2
    _opt_in_type = CodingWorkerOptInSemanticBaseV2
    _receipt_type = CodingWorkerReceiptSemanticBaseV2
    _gate_type = CodingWorkerStartGateSemanticBaseV2
    _preview_type = CodingWorkerStreamRetirementPreviewV2
    _supervisor_type = CodingWorkerSupervisorSemanticBaseV2


@history_record
class CodingWorkerProductCutoverIndexV2(_IndexMethods):
    _archive_type = CodingWorkerNoEffectArchiveV2
    _stream_type = CodingWorkerStreamCutoverV2


CodingWorkerStreamCutoverV2._wire_schema = (
    CodingWorkerStreamCutoverV2._make_wire_schema()
)


__all__ = ["CodingWorkerProductCutoverIndexV2", "CodingWorkerStreamCutoverV2"]
