"""Product-bound Windows Worker decisions from current selection and release."""

from __future__ import annotations

from loushang.harness.package_product._coding_worker_windows_installed_backend import (
    CodingWindowsWorkerInstalledBackendV1,
)
from loushang.harness.package_product._worker_product_authority import (
    _WindowsWorkerProductOptInAuthority,
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
)
from loushang.harness.worker.history._windows_record_journals import (
    CodingWindowsWorkerOptInJournal,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerOptInV1,
)

from .product_worker_opt_in_owner import _CodingWorkerOptInPolicy


class CodingWindowsWorkerProductOptInOwner(
    _CodingWorkerOptInPolicy,
    _WindowsWorkerProductOptInAuthority[
        CodingWorkerOptInDecisionV1, CodingWorkerOptInV1
    ]
):
    _journal_type = CodingWindowsWorkerOptInJournal
    _backend_type = CodingWindowsWorkerInstalledBackendV1


__all__ = ["CodingWindowsWorkerProductOptInOwner"]
