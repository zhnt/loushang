"""Fixed Product custody for the explicit Coding Worker activation state.

The generic C5 coordinator may use this CAS port only when the selected
Product has a Worker candidate policy. Opening it does not select a Worker or
grant process recovery authority.
"""

from __future__ import annotations

from loushang.harness.package_product._linux_worker_recovery import (
    ProductActivationStateStore,
)
from loushang.harness.package_product._worker_history_access import (
    WindowsProductActivationStateStore,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)

from .product_worker_activation_state_journal import (
    CodingProductWorkerActivationStateJournal,
)
from .product_worker_windows_activation_state_journal import (
    CodingWindowsWorkerActivationStateJournal,
)


class CodingProductWorkerActivationStateStore(ProductActivationStateStore):
    """Epoch-checked Product binding around one private durable C5 journal."""

    _product_id = "coding"
    _journal_type = CodingProductWorkerActivationStateJournal
    _invalid_product = "Coding Worker activation state requires a Product owner"
    _candidate_required = "Coding Worker candidate owner is required"

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        super().__init__(product)


def open_coding_product_worker_activation_state_store(
    product: PosixLocalWheelProductSessionOwner,
) -> CodingProductWorkerActivationStateStore:
    """Bind one explicit Worker candidate to its Product-fixed state root."""

    return CodingProductWorkerActivationStateStore(product)


class CodingWindowsWorkerActivationStateStore(WindowsProductActivationStateStore):
    """Bind Windows C5 CAS writes to the selected Coding Worker Product."""

    _product_id = "coding"
    _journal_type = CodingWindowsWorkerActivationStateJournal
    _invalid_product = "Windows Worker activation state requires a Product owner"
    _candidate_required = "Windows Worker candidate owner is required"


def open_coding_windows_product_worker_activation_state_store(
    product: WindowsLocalWheelProductSessionOwner,
) -> CodingWindowsWorkerActivationStateStore:
    """Open the production C5 port only under a candidate Product policy."""

    return CodingWindowsWorkerActivationStateStore(product)


__all__ = [
    "CodingProductWorkerActivationStateStore",
    "CodingWindowsWorkerActivationStateStore",
    "open_coding_product_worker_activation_state_store",
    "open_coding_windows_product_worker_activation_state_store",
]
