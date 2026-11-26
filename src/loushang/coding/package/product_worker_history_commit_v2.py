"""Commit the single Product Worker V2 owner after physical cutover proof.

The caller must hold Product runtime quiescence, the GC write gate, and a
pinned state root. This primitive additionally locks the five existing stream
locks in fixed order. The owner file is the only authority transition.
"""

from __future__ import annotations

from typing import cast

from loushang.harness.journal._rooted_io import RootedFile
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)

from .product_worker_history_cutover_v2 import CodingWorkerProductCutoverIndexV2
from .product_worker_history_preflight_v2 import _PRODUCT_HISTORY_CUTOVER
from .product_worker_history_prepared_v2 import CodingWorkerPreparedProductCutoverV2
from .product_worker_history_read_v2 import _HISTORY_PUBLICATION


class CodingWorkerV2OwnerCommitError(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def commit_coding_worker_v2_owner_under_guard(
    rooted: RootedFile, *, prepared: CodingWorkerPreparedProductCutoverV2
) -> CodingWorkerProductCutoverIndexV2:
    """Publish one durable owner; a retry may only accept that exact owner."""
    return cast(
        CodingWorkerProductCutoverIndexV2,
        _HISTORY_PUBLICATION.commit_under_guard(
            rooted,
            prepared=prepared,
            error_type=CodingWorkerV2OwnerCommitError,
        ),
    )


def commit_coding_product_worker_v2_owner(
    product: PosixLocalWheelProductSessionOwner,
    *,
    first_retained_generations: tuple[int, ...],
) -> CodingWorkerProductCutoverIndexV2:
    """Reprove staged Product facts under custody, then publish one owner."""

    return cast(
        CodingWorkerProductCutoverIndexV2,
        _PRODUCT_HISTORY_CUTOVER.commit(
            product,
            publication=_HISTORY_PUBLICATION,
            error_type=CodingWorkerV2OwnerCommitError,
            first_retained_generations=first_retained_generations,
        ),
    )


__all__ = [
    "CodingWorkerV2OwnerCommitError",
    "commit_coding_product_worker_v2_owner",
    "commit_coding_worker_v2_owner_under_guard",
]
