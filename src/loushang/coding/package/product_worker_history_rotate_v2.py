"""Seal low-volume V1 Worker streams under Product custody for V2 cutover.

This only creates durable empty successor generations. A later Product
checkpoint and cutover preflight still decide whether any source may retire.
"""

from .product_worker_history_preflight_v2 import (
    _PRODUCT_HISTORY_CUTOVER,
    CodingWorkerV2SealError,
)

seal_coding_product_worker_v1_history_for_v2 = _PRODUCT_HISTORY_CUTOVER.seal_history


__all__ = [
    "CodingWorkerV2SealError",
    "seal_coding_product_worker_v1_history_for_v2",
]
