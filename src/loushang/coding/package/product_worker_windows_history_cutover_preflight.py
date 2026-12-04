"""Reprove a Windows Worker cutover candidate without publishing an owner."""

from __future__ import annotations

from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)

from .product_worker_windows_history_cutover_record import (
    CodingWindowsWorkerHistoryCutoverRecordV1,
)
from .product_worker_windows_persisted_bases import (
    _PERSISTED_HISTORY,
)


def review_coding_windows_worker_history_cutover_candidate(
    product: WindowsLocalWheelProductSessionOwner,
) -> CodingWindowsWorkerHistoryCutoverRecordV1:
    """Return exact marker bytes only while old sources still prove the bases.

    The caller receives an inert value. This method has no marker writer and
    cannot grant retirement or new-Session authority.
    """

    return _PERSISTED_HISTORY.review_cutover_candidate(
        product,
        record_type=CodingWindowsWorkerHistoryCutoverRecordV1,
    )


__all__ = ["review_coding_windows_worker_history_cutover_candidate"]
