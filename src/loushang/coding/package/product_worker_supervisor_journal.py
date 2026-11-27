"""Coding policy and access binding for the shared rooted Worker Supervisor."""

from __future__ import annotations

import os

from loushang.coding.package.worker_history_access import (
    _CodingHistoryAccess as _CodingHistoryAccess,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._rooted_supervisor import RootedSupervisorJournal


class CodingProductWorkerSupervisorJournal(RootedSupervisorJournal):
    """Keep original Coding admission while the Worker owns history mechanics."""

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        if os.name != "posix":
            raise RuntimeError("Coding Worker POSIX Supervisor journal is unavailable")
        if (
            not isinstance(product, PosixLocalWheelProductSessionOwner)
            or product.policy.product_id != "coding"
        ):
            raise TypeError("Coding Worker Product owner is required")
        # Resolve the original path before loading the pure, fixed value family.
        path = product.state_root / "worker-supervisor.jsonl"
        from .product_worker_history_read_v2 import _HISTORY_READER

        super().__init__(
            path, access=_CodingHistoryAccess(product), history_reader=_HISTORY_READER
        )


__all__ = ["CodingProductWorkerSupervisorJournal"]
