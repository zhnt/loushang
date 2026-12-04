"""Durably retire only Worker V2 generations named by the Product owner."""

from .product_worker_history_preflight_v2 import (
    _PRODUCT_HISTORY_CUTOVER,
    CodingWorkerV2RetirementError,
)

retire_coding_worker_v2_history_under_guard = _PRODUCT_HISTORY_CUTOVER.retire_under_guard
retire_coding_product_worker_v2_history = _PRODUCT_HISTORY_CUTOVER.retire_history


__all__ = [
    "CodingWorkerV2RetirementError",
    "retire_coding_product_worker_v2_history",
    "retire_coding_worker_v2_history_under_guard",
]
