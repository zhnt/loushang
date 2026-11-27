"""Product-bound Windows Worker decisions from current selection and release."""

from __future__ import annotations

from loushang.harness.package_product._worker_product_authority import (
    _WindowsWorkerProductOptInAuthority,
)

from .product_worker_opt_in import CodingWorkerOptInDecisionV1
from .product_worker_opt_in_owner import _CodingWorkerOptInPolicy
from .product_worker_policy import CodingWorkerOptInV1
from .product_worker_windows_backend_release import _require_candidate_product
from .product_worker_windows_installed_backend import (
    read_coding_windows_worker_installed_backend_release,
)
from .product_worker_windows_opt_in_journal import CodingWindowsWorkerOptInJournal


class CodingWindowsWorkerProductOptInOwner(
    _CodingWorkerOptInPolicy,
    _WindowsWorkerProductOptInAuthority[
        CodingWorkerOptInDecisionV1, CodingWorkerOptInV1
    ]
):
    _journal_type = CodingWindowsWorkerOptInJournal
    _admit_product = staticmethod(_require_candidate_product)
    _read_backend = staticmethod(read_coding_windows_worker_installed_backend_release)


__all__ = ["CodingWindowsWorkerProductOptInOwner"]
