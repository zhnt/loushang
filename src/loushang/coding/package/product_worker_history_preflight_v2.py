"""Read-only Product custody check before Worker history V2 publication.

No cutover file is written here. A publisher must retain the same lock order,
reopen this evidence, and durably commit all five streams together.
"""

from __future__ import annotations

from loushang.harness.package_product._linux_worker_history import (
    PosixProductHistoryCommands,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._publication import HistoryPublication

from .product_worker_history_cutover_v2 import CodingWorkerProductCutoverIndexV2
from .product_worker_history_prepared_v2 import (
    CodingWorkerPreparedProductCutoverV2,
    CodingWorkerV2PreparationIntent,
)
from .product_worker_history_read_v2 import _HISTORY_READER
from .product_worker_history_retention import (
    CodingWorkerHistoryRetentionReviewV1,
    _history_proof_bindings,
)


class CodingWorkerCutoverPreflightError(WorkerOperationError):
    pass


class CodingWorkerV2OwnerCommitError(WorkerOperationError):
    pass


class CodingWorkerV2RetirementError(WorkerOperationError):
    pass


class CodingWorkerV2SealError(WorkerOperationError):
    pass


# Keep original exception references importable from their pickle modules.
CodingWorkerV2OwnerCommitError.__module__ = "loushang.coding.package.product_worker_history_commit_v2"
CodingWorkerV2RetirementError.__module__ = "loushang.coding.package.product_worker_history_retire_v2"
CodingWorkerV2SealError.__module__ = "loushang.coding.package.product_worker_history_rotate_v2"

_PRODUCT_HISTORY_CUTOVER: PosixProductHistoryCommands[
    CodingWorkerHistoryRetentionReviewV1, CodingWorkerPreparedProductCutoverV2,
    CodingWorkerV2PreparationIntent, CodingWorkerProductCutoverIndexV2,
] = PosixProductHistoryCommands(
    product_id="coding",
    product_label="Coding",
    bindings_for_product=_history_proof_bindings,
    prepared_type=CodingWorkerPreparedProductCutoverV2,
    preflight_error_type=CodingWorkerCutoverPreflightError,
    commit_error_type=CodingWorkerV2OwnerCommitError,
    retirement_error_type=CodingWorkerV2RetirementError,
    seal_error_type=CodingWorkerV2SealError,
    publication=HistoryPublication(_HISTORY_READER),
)


prepare_coding_product_worker_history_cutover_v2 = _PRODUCT_HISTORY_CUTOVER.prepare


__all__ = [
    "CodingWorkerCutoverPreflightError",
    "prepare_coding_product_worker_history_cutover_v2",
]
