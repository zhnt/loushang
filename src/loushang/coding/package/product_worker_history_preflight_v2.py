"""Read-only Product custody check before Worker history V2 publication.

No cutover file is written here. A publisher must retain the same lock order,
reopen this evidence, and durably commit all five streams together.
"""

from __future__ import annotations

from loushang.harness.package_product._linux_worker_history import (
    PosixProductHistoryCutover,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)

from .product_worker_history_prepared_v2 import CodingWorkerPreparedProductCutoverV2
from .product_worker_history_retention import _history_proof_bindings


class CodingWorkerCutoverPreflightError(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


_PRODUCT_HISTORY_CUTOVER = PosixProductHistoryCutover(
    product_id="coding",
    product_label="Coding",
    bindings_for_product=lambda: _history_proof_bindings(),
    prepared_type=CodingWorkerPreparedProductCutoverV2,
    preflight_error_type=CodingWorkerCutoverPreflightError,
)


def prepare_coding_product_worker_history_cutover_v2(
    product: PosixLocalWheelProductSessionOwner,
    *,
    first_retained_generations: tuple[int, ...],
) -> CodingWorkerPreparedProductCutoverV2:
    """Reopen all Product references and V1 bytes under one custody period."""

    return _PRODUCT_HISTORY_CUTOVER.prepare(
        product, first_retained_generations=first_retained_generations
    )


__all__ = [
    "CodingWorkerCutoverPreflightError",
    "prepare_coding_product_worker_history_cutover_v2",
]
