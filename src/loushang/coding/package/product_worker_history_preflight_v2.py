"""Read-only Product custody check before Worker history V2 publication.

No cutover file is written here. A publisher must retain the same lock order,
reopen this evidence, and durably commit all five streams together.
"""

from __future__ import annotations

from loushang.harness.package_product._linux_worker_history import (
    PosixProductHistoryCommands,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._cutover import (
    CodingWorkerProductCutoverIndexV2,
)
from loushang.harness.worker.history._preparation import (
    CodingWorkerV2PreparationIntent,
)
from loushang.harness.worker.history._prepared import (
    CodingWorkerPreparedProductCutoverV2,
)
from loushang.harness.worker.history._publication import HistoryPublication
from loushang.harness.worker.history._read_v2 import (
    _CODING_HISTORY_READER as _HISTORY_READER,
)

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
