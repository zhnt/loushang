"""Settle one Linux Worker C5 attempt after exact offline crash recovery."""

from __future__ import annotations

from .product_worker_registered_recovery import _REGISTERED_RECOVERY


class CodingWorkerCrashC5SettlementError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


settle_coding_product_worker_crash_c5 = _REGISTERED_RECOVERY.settle_crash_c5


__all__ = [
    "CodingWorkerCrashC5SettlementError",
    "settle_coding_product_worker_crash_c5",
]
