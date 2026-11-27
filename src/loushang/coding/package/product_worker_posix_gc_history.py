"""Read-only Linux Worker history proof for Product Package GC.

This authorizes only Package root deletion after complete attempt settlement.
It keeps every Worker journal and grants no history pruning authority.
"""

from __future__ import annotations

from loushang.harness.package_product._linux_worker_history import (
    PosixProductWorkerGcHistoryAuthority,
)

from .product_worker_history_retention import _history_proof_bindings


class CodingPosixWorkerGcHistoryAuthority(PosixProductWorkerGcHistoryAuthority):
    """Join all retained Product attempts under the GC owner's existing guard."""

    _product_id = "coding"
    _invalid_product = "Coding Linux Worker GC requires its Product owner"
    _bindings = staticmethod(_history_proof_bindings)


__all__ = ["CodingPosixWorkerGcHistoryAuthority"]
