"""Durably retire only Worker V2 generations named by the Product owner."""

from __future__ import annotations

from loushang.harness.journal._rooted_io import RootedFile
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_history_preflight_v2 import _PRODUCT_HISTORY_CUTOVER


class CodingWorkerV2RetirementError(WorkerOperationError):
    pass


def retire_coding_worker_v2_history_under_guard(rooted: RootedFile) -> bool:
    """Write exact deletion debt before unlinking any retired source bytes."""
    return _PRODUCT_HISTORY_CUTOVER.publication.retire_under_guard(
        rooted, error_type=CodingWorkerV2RetirementError
    )


def retire_coding_product_worker_v2_history(
    product: PosixLocalWheelProductSessionOwner,
) -> bool:
    """Retire owner-authorized bytes under Product runtime and GC custody."""

    return _PRODUCT_HISTORY_CUTOVER.retire(
        product, error_type=CodingWorkerV2RetirementError
    )


__all__ = [
    "CodingWorkerV2RetirementError",
    "retire_coding_product_worker_v2_history",
    "retire_coding_worker_v2_history_under_guard",
]
