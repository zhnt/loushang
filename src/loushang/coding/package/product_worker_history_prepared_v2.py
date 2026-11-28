"""Prepare all five typed Worker history cutovers from one anchored V1 view.

Preparation is read-only. Product publication must reopen the sources under
its runtime and GC gates before making the cutover index authoritative.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.worker._segmented_history import (
    CodingWorkerSegmentedHistoryV1 as CodingWorkerSegmentedHistoryV1,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._preparation import (
    PreparationHistory,
    _PreparationIntentMethods,
)
from loushang.harness.worker.history._prepared import (
    _PreparedMethods,
    require_retained_reference_closure,
)

from .product_worker_activation_base_v2 import CodingWorkerActivationSemanticBaseV2
from .product_worker_activation_history import CodingProductWorkerRetainedAttemptV1
from .product_worker_history_cutover_v2 import (
    CodingWorkerProductCutoverIndexV2,
    CodingWorkerStreamCutoverV2,
)
from .product_worker_no_effect_archive_v2 import CodingWorkerNoEffectArchiveV2
from .product_worker_opt_in_base_v2 import CodingWorkerOptInSemanticBaseV2
from .product_worker_receipt import (
    CodingWorkerReceiptRecordV1 as CodingWorkerReceiptRecordV1,
)
from .product_worker_receipt_base_v2 import CodingWorkerReceiptSemanticBaseV2
from .product_worker_start_gate_base_v2 import CodingWorkerStartGateSemanticBaseV2
from .product_worker_supervisor_base_v2 import CodingWorkerSupervisorSemanticBaseV2

CodingWorkerTypedBasesV2 = tuple[
    CodingWorkerOptInSemanticBaseV2,
    CodingWorkerReceiptSemanticBaseV2,
    CodingWorkerActivationSemanticBaseV2,
    CodingWorkerStartGateSemanticBaseV2,
    CodingWorkerSupervisorSemanticBaseV2,
]


require_coding_worker_v2_retained_reference_closure = require_retained_reference_closure


@dataclass(frozen=True, slots=True)
class CodingWorkerPreparedProductCutoverV2(_PreparedMethods):
    index: CodingWorkerProductCutoverIndexV2
    streams: tuple[CodingWorkerStreamCutoverV2, ...]
    semantic_bases: CodingWorkerTypedBasesV2
    no_effect_archive: CodingWorkerNoEffectArchiveV2 | None = None
    _retained_type = CodingProductWorkerRetainedAttemptV1
    _index_type = CodingWorkerProductCutoverIndexV2


class CodingWorkerV2PreparationError(WorkerOperationError):
    pass


@history_record
class CodingWorkerV2PreparationIntent(_PreparationIntentMethods):
    _prepared_type = CodingWorkerPreparedProductCutoverV2


# The historical command module re-exports these values for old pickle data.
for _record in (CodingWorkerV2PreparationIntent, CodingWorkerV2PreparationError):
    _record.__module__ = "loushang.coding.package_product_worker_history_stage_v2"

CodingWorkerV2PreparationIntent._wire_schema = (
    CodingWorkerV2PreparationIntent._make_wire_schema()
)
_PREPARATION_HISTORY = PreparationHistory(
    CodingWorkerPreparedProductCutoverV2,
    CodingWorkerV2PreparationIntent,
    CodingWorkerV2PreparationError,
)


require_coding_worker_no_effect_archive_sources = (
    CodingWorkerPreparedProductCutoverV2._require_archive_sources
)


__all__ = [
    "CodingWorkerPreparedProductCutoverV2",
    "CodingWorkerTypedBasesV2",
    "require_coding_worker_v2_retained_reference_closure",
]
