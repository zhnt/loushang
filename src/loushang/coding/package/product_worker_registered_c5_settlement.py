"""Settle one registered Linux Worker only after its no-effect repair closes."""

from __future__ import annotations

from .product_worker_registered_recovery import _REGISTERED_RECOVERY


class CodingWorkerRegisteredC5SettlementError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


settle_coding_product_worker_registered_c5 = _REGISTERED_RECOVERY.settle_registered_c5


__all__ = [
    "CodingWorkerRegisteredC5SettlementError",
    "settle_coding_product_worker_registered_c5",
]
