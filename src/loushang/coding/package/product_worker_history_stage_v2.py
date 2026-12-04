"""Durable but non-authoritative Worker V2 Product preparation artifacts.

An intent is written before any artifact, so a crash leaves either no change
or a named, resumable V1-only preparation. The Product owner index is separate.
"""

from .product_worker_history_preflight_v2 import _PRODUCT_HISTORY_CUTOVER

stage_coding_worker_v2_preparation = _PRODUCT_HISTORY_CUTOVER.stage_under_guard
read_coding_worker_v2_preparation = _PRODUCT_HISTORY_CUTOVER.read_under_guard
rollback_coding_worker_v2_preparation = _PRODUCT_HISTORY_CUTOVER.rollback_under_guard
stage_coding_product_worker_v2_preparation = _PRODUCT_HISTORY_CUTOVER.stage
rollback_coding_product_worker_v2_preparation = _PRODUCT_HISTORY_CUTOVER.rollback


__all__ = [
    "read_coding_worker_v2_preparation",
    "rollback_coding_product_worker_v2_preparation",
    "rollback_coding_worker_v2_preparation",
    "stage_coding_product_worker_v2_preparation",
    "stage_coding_worker_v2_preparation",
]
