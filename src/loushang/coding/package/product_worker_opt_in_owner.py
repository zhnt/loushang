"""Compatibility exports for the shared POSIX Worker opt-in owner."""

from loushang.harness.package_product._worker_product_authority import (
    CodingWorkerProductOptInError,
    CodingWorkerProductOptInOwner,
)
from loushang.harness.package_product._worker_product_authority import (
    _CodingWorkerOptInPolicy as _CodingWorkerOptInPolicy,
)

__all__ = ["CodingWorkerProductOptInError", "CodingWorkerProductOptInOwner"]
