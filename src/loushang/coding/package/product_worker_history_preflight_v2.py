"""Read-only Product custody check before Worker history V2 publication.

No cutover file is written here. A publisher must retain the same lock order,
reopen this evidence, and durably commit all five streams together.
"""

from __future__ import annotations

from loushang.harness.package_product._linux_worker_history import (
    PosixProductHistoryCutover,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._publication import HistoryPublication

from .product_worker_history_prepared_v2 import CodingWorkerPreparedProductCutoverV2
from .product_worker_history_read_v2 import _HISTORY_READER
from .product_worker_history_retention import _history_proof_bindings


class CodingWorkerCutoverPreflightError(WorkerOperationError):
    pass


_PRODUCT_HISTORY_CUTOVER = PosixProductHistoryCutover(
    product_id="coding",
    product_label="Coding",
    bindings_for_product=_history_proof_bindings,
    prepared_type=CodingWorkerPreparedProductCutoverV2,
    preflight_error_type=CodingWorkerCutoverPreflightError,
    publication=HistoryPublication(_HISTORY_READER),
)


prepare_coding_product_worker_history_cutover_v2 = _PRODUCT_HISTORY_CUTOVER.prepare


__all__ = [
    "CodingWorkerCutoverPreflightError",
    "prepare_coding_product_worker_history_cutover_v2",
]
