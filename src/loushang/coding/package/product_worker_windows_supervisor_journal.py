"""Coding admission and limits for shared Windows Supervisor custody."""

from __future__ import annotations

from loushang.harness.package_product._worker_history_access import (
    bind_windows_worker_history_initializer,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._windows_product_journals import (
    WindowsSupervisorJournal,
)

_MAX_RECORDS = 4096
_MAX_BYTES = 16 * 1024 * 1024


class CodingWindowsProductWorkerSupervisorJournal(WindowsSupervisorJournal):
    """Reuse the Supervisor state machine with Product-pinned native I/O."""

    _max_bytes = staticmethod(lambda: _MAX_BYTES)
    _max_records = staticmethod(lambda: _MAX_RECORDS)

    __init__ = bind_windows_worker_history_initializer(
        WindowsSupervisorJournal.__init__, product_id="coding",
        unavailable="Windows Worker Supervisor Product owner is invalid",
    )


def open_coding_windows_product_worker_supervisor_journal(
    product: WindowsLocalWheelProductSessionOwner,
) -> CodingWindowsProductWorkerSupervisorJournal:
    return CodingWindowsProductWorkerSupervisorJournal(product)


__all__ = [
    "CodingWindowsProductWorkerSupervisorJournal",
    "open_coding_windows_product_worker_supervisor_journal",
]
