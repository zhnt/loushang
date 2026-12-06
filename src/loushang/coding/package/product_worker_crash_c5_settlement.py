"""Settle one Linux Worker C5 attempt after exact offline crash recovery."""

from __future__ import annotations

from loushang.harness.package_product._linux_worker_recovery import (
    CodingWorkerCrashC5SettlementError,
)

from .product_worker_registered_recovery import _REGISTERED_RECOVERY

settle_coding_product_worker_crash_c5 = _REGISTERED_RECOVERY.settle_crash_c5


__all__ = [
    "CodingWorkerCrashC5SettlementError",
    "settle_coding_product_worker_crash_c5",
]
