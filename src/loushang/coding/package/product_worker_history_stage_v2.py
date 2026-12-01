"""Durable but non-authoritative Worker V2 Product preparation artifacts.

An intent is written before any artifact, so a crash leaves either no change
or a named, resumable V1-only preparation. The Product owner index is separate.
"""

from __future__ import annotations

from typing import cast

from loushang.harness.journal._rooted_io import RootedFile
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)

from .product_worker_history_preflight_v2 import _PRODUCT_HISTORY_CUTOVER
from .product_worker_history_prepared_v2 import (
    _PREPARATION_HISTORY,
    CodingWorkerPreparedProductCutoverV2,
    CodingWorkerV2PreparationError,
    CodingWorkerV2PreparationIntent,
)


def stage_coding_worker_v2_preparation(
    rooted: RootedFile, *, prepared: CodingWorkerPreparedProductCutoverV2
) -> CodingWorkerV2PreparationIntent:
    """Durably stage exact bytes; retries complete only the same intent."""
    return _PREPARATION_HISTORY.stage(rooted, prepared=prepared)


def read_coding_worker_v2_preparation(
    rooted: RootedFile,
) -> CodingWorkerPreparedProductCutoverV2 | None:
    """Verify all staged bytes; this never selects V2 as Product authority."""
    return _PREPARATION_HISTORY.read(rooted)


def rollback_coding_worker_v2_preparation(rooted: RootedFile) -> bool:
    """Remove only intent-owned bytes while no Product owner index exists."""
    return _PREPARATION_HISTORY.rollback(rooted)


def stage_coding_product_worker_v2_preparation(
    product: PosixLocalWheelProductSessionOwner,
    *,
    first_retained_generations: tuple[int, ...],
) -> CodingWorkerV2PreparationIntent:
    """Prepare and stage under the same Product runtime and GC custody."""

    return cast(
        CodingWorkerV2PreparationIntent,
        _PRODUCT_HISTORY_CUTOVER.stage(
            product, first_retained_generations=first_retained_generations
        ),
    )


rollback_coding_product_worker_v2_preparation = _PRODUCT_HISTORY_CUTOVER.rollback


__all__ = [
    "CodingWorkerV2PreparationError",
    "CodingWorkerV2PreparationIntent",
    "read_coding_worker_v2_preparation",
    "rollback_coding_product_worker_v2_preparation",
    "rollback_coding_worker_v2_preparation",
    "stage_coding_product_worker_v2_preparation",
    "stage_coding_worker_v2_preparation",
]
