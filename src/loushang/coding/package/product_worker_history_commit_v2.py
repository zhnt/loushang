"""Commit the single Product Worker V2 owner after physical cutover proof.

The caller must hold Product runtime quiescence, the GC write gate, and a
pinned state root. This primitive additionally locks the five existing stream
locks in fixed order. The owner file is the only authority transition.
"""

from .product_worker_history_preflight_v2 import (
    _PRODUCT_HISTORY_CUTOVER,
    CodingWorkerV2OwnerCommitError,
)

commit_coding_worker_v2_owner_under_guard = _PRODUCT_HISTORY_CUTOVER.commit_under_guard
commit_coding_product_worker_v2_owner = _PRODUCT_HISTORY_CUTOVER.commit_owner


__all__ = [
    "CodingWorkerV2OwnerCommitError",
    "commit_coding_product_worker_v2_owner",
    "commit_coding_worker_v2_owner_under_guard",
]
