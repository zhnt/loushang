"""Strict physical V2 Worker history reader after a Product owner commit.

The V1 segment manifest remains the generation metadata. The Product owner
index selects V2; missing retired files require an exact deletion ledger.
"""

from __future__ import annotations

from typing import TypeAlias

from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._activation_base import (
    CodingWorkerActivationReplayV2,
)
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInReplayV2,
)
from loushang.harness.worker.history._read_v2 import (
    RetainedHistoryReader,
    _RetainedHistoryFields,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptReplayV2,
)
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateReplayV2,
)
from loushang.harness.worker.history._supervisor import CodingWorkerSupervisorReplayV2

from .product_worker_history_checkpoint import _CHECKPOINT_HISTORY
from .product_worker_history_deletion_v2 import CodingWorkerV2DeletionLedger
from .product_worker_history_prepared_v2 import (
    _PREPARATION_HISTORY,
)
from .product_worker_history_prepared_v2 import (
    CodingWorkerPreparedProductCutoverV2 as CodingWorkerPreparedProductCutoverV2,
)

CodingWorkerV2Replay: TypeAlias = (
    CodingWorkerOptInReplayV2
    | CodingWorkerReceiptReplayV2
    | CodingWorkerActivationReplayV2
    | CodingWorkerStartGateReplayV2
    | CodingWorkerSupervisorReplayV2
)


class CodingWorkerV2ReadError(WorkerOperationError):
    pass


@history_record
class CodingWorkerV2RetainedHistory(_RetainedHistoryFields):
    replay: CodingWorkerV2Replay


_HISTORY_READER = RetainedHistoryReader(
    preparation=_PREPARATION_HISTORY,
    checkpoints=_CHECKPOINT_HISTORY,
    ledger_type=CodingWorkerV2DeletionLedger,
    history_type=CodingWorkerV2RetainedHistory,
    error_type=CodingWorkerV2ReadError,
)


read_coding_worker_v2_retained_history = _HISTORY_READER.read


verify_coding_worker_v2_precommit_history = _HISTORY_READER.verify_precommit


__all__ = [
    "CodingWorkerV2ReadError",
    "CodingWorkerV2Replay",
    "CodingWorkerV2RetainedHistory",
    "read_coding_worker_v2_retained_history",
    "verify_coding_worker_v2_precommit_history",
]
