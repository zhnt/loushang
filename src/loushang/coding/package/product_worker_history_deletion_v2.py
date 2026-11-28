"""Exact V2 source-deletion debt bound to one committed Product owner index.

The ledger allows a V2 reader to tolerate only named retired segments being
absent. Its presence does not by itself delete a file or authorize Package GC.
"""

from __future__ import annotations

from loushang.harness.worker.history._base_codec import (
    bind_history_schema,
    history_record,
)
from loushang.harness.worker.history._deletion import _DeletionLedgerMethods

from .product_worker_history_prepared_v2 import CodingWorkerPreparedProductCutoverV2


@bind_history_schema
@history_record
class CodingWorkerV2DeletionLedger(_DeletionLedgerMethods):
    _prepared_type = CodingWorkerPreparedProductCutoverV2


__all__ = ["CodingWorkerV2DeletionLedger"]
