"""Product-owned, default-dark opt-in for one selected local Worker candidate."""

from __future__ import annotations

from typing import ClassVar

from loushang.harness.package_product._coding_worker_installed_native import (
    open_coding_product_installed_worker_release_reader,
)
from loushang.harness.package_product._worker_product_authority import (
    _PosixWorkerProductOptInAuthority,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
    CodingWorkerOptInRetentionProjectionV1,
    _OptInValue,
)
from loushang.harness.worker.history._opt_in_store import CodingWorkerOptInJournal
from loushang.harness.worker.product_facts import (
    CodingWorkerOptInV1,
)


class CodingWorkerProductOptInError(WorkerOperationError):
    pass


class _CodingWorkerOptInPolicy:
    _opt_in_error: ClassVar[type[RuntimeError]] = CodingWorkerProductOptInError
    _error_prefix: ClassVar[str] = "coding_worker_"
    _product_id: ClassVar[str] = "coding"
    _requiredness_error: ClassVar[str] = "Coding Worker requiredness must be boolean"
    _selection_error_prefix: ClassVar[str] = "coding_worker"
    _opt_in_type: ClassVar[type[_OptInValue]] = CodingWorkerOptInV1


class CodingWorkerProductOptInOwner(
    _CodingWorkerOptInPolicy,
    _PosixWorkerProductOptInAuthority[
        CodingWorkerOptInDecisionV1,
        CodingWorkerOptInRetentionProjectionV1,
        CodingWorkerOptInV1,
    ]
):
    """Derive an operator decision from current Product facts, without launching."""

    _candidate_required = "Coding Worker candidate Product owner is required"
    _journal_type = CodingWorkerOptInJournal
    _open_native_reader = staticmethod(open_coding_product_installed_worker_release_reader)


__all__ = ["CodingWorkerProductOptInError", "CodingWorkerProductOptInOwner"]
