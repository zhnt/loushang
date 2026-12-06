"""Strict physical V2 Worker history reader after a Product owner commit.

The V1 segment manifest remains the generation metadata. The Product owner
index selects V2; missing retired files require an exact deletion ledger.
"""

from __future__ import annotations

from loushang.harness.worker.history._read_v2 import (
    CodingWorkerV2ReadError,
    CodingWorkerV2Replay,
    CodingWorkerV2RetainedHistory,
    RetainedHistoryReader,
)

from .product_worker_history_checkpoint import _CHECKPOINT_HISTORY
from .product_worker_history_deletion_v2 import CodingWorkerV2DeletionLedger
from .product_worker_history_prepared_v2 import (
    _PREPARATION_HISTORY,
)
from .product_worker_history_prepared_v2 import (
    CodingWorkerPreparedProductCutoverV2 as CodingWorkerPreparedProductCutoverV2,
)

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
