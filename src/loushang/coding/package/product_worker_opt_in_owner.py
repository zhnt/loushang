"""Product-owned, default-dark opt-in for one selected local Worker candidate."""

from __future__ import annotations

from loushang.harness.package_product._worker_product_authority import (
    _PosixWorkerProductOptInAuthority,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_installed_native import (
    open_coding_product_installed_worker_release_reader,
)
from .product_worker_opt_in import (
    CodingWorkerOptInDecisionV1,
    CodingWorkerOptInJournal,
    CodingWorkerOptInRetentionProjectionV1,
)
from .product_worker_policy import CodingWorkerOptInV1


class CodingWorkerProductOptInError(WorkerOperationError):
    pass


class CodingWorkerProductOptInOwner(
    _PosixWorkerProductOptInAuthority[
        CodingWorkerOptInDecisionV1,
        CodingWorkerOptInRetentionProjectionV1,
        CodingWorkerOptInV1,
    ]
):
    """Derive an operator decision from current Product facts, without launching."""

    _opt_in_error = CodingWorkerProductOptInError
    _error_prefix = "coding_worker_"
    _product_id = "coding"
    _requiredness_error = "Coding Worker requiredness must be boolean"
    _selection_error_prefix = "coding_worker"
    _opt_in_type = CodingWorkerOptInV1

    _candidate_required = "Coding Worker candidate Product owner is required"
    _journal_type = CodingWorkerOptInJournal
    _open_native_reader = staticmethod(open_coding_product_installed_worker_release_reader)


__all__ = ["CodingWorkerProductOptInError", "CodingWorkerProductOptInOwner"]
