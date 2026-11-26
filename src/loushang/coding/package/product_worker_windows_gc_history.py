"""Coding-owned proof that retained Windows Worker history has no GC debt.

The Product GC owner keeps audit history in place. This reader only permits
Package root deletion after every observed attempt has a complete retirement
proof; unknown, partial, or changed history fails closed.
"""

from __future__ import annotations

from loushang.harness.package_product._windows_worker_recovery import (
    WindowsProductWorkerGcHistoryAuthority,
)
from loushang.harness.worker.history._windows_sources import (
    WindowsHistoryNames as WindowsHistoryNames,
)

from .product_worker_windows_recovery_inventory import (
    _HISTORY_INVENTORY,
    _current_after_verified_retirements_under_gc_guard,
)


class CodingWindowsWorkerGcHistoryAuthority(WindowsProductWorkerGcHistoryAuthority):
    """Read-only Coding proof consumed by the Product Package GC owner."""

    _journals = _HISTORY_INVENTORY
    _current_attempts = staticmethod(_current_after_verified_retirements_under_gc_guard)
    _invalid_product = "Coding Windows Worker GC requires its Product owner"


__all__ = ["CodingWindowsWorkerGcHistoryAuthority"]
