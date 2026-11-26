"""Read Windows Worker semantic bases without trusting retired source journals.

The checkpoint and all six immutable bases must agree before a later Product
owner can consider switching readers. This reader grants no cutover or deletion.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING

from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._windows_persisted import (
    _WindowsPersistedBasesMethods,
)

from .product_worker_windows_c5_base import CodingWindowsWorkerC5SemanticBaseV1
from .product_worker_windows_checkpoint import (
    _HISTORY_COMMANDS,
    CodingWindowsWorkerHistoryCheckpointV1,
)
from .product_worker_windows_history_join import (
    CodingWindowsWorkerHistorySemanticJoinV1,
)
from .product_worker_windows_launch_intent_base import (
    CodingWindowsWorkerLaunchIntentSemanticBaseV1,
)
from .product_worker_windows_opt_in_base import CodingWindowsWorkerOptInSemanticBaseV1
from .product_worker_windows_provisioning_base import (
    CodingWindowsWorkerNativeProvisioningSemanticBaseV1,
)
from .product_worker_windows_receipt_base import (
    CodingWindowsWorkerReceiptSemanticBaseV1,
)
from .product_worker_windows_supervisor_base import (
    CodingWindowsWorkerSupervisorSemanticBaseV1,
)

if TYPE_CHECKING:
    from .product_worker_windows_history_cutover_record import (
        CodingWindowsWorkerHistoryCutoverRecordV1,
    )


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerPersistedBasesV1(_WindowsPersistedBasesMethods):
    _checkpoint_type = CodingWindowsWorkerHistoryCheckpointV1
    _join_type = CodingWindowsWorkerHistorySemanticJoinV1

    checkpoint: CodingWindowsWorkerHistoryCheckpointV1
    opt_in: CodingWindowsWorkerOptInSemanticBaseV1
    receipt: CodingWindowsWorkerReceiptSemanticBaseV1
    supervisor: CodingWindowsWorkerSupervisorSemanticBaseV1
    c5: CodingWindowsWorkerC5SemanticBaseV1
    launch_intent: CodingWindowsWorkerLaunchIntentSemanticBaseV1
    native_provisioning: CodingWindowsWorkerNativeProvisioningSemanticBaseV1


def _persisted_cutover_codec() -> Callable[
    [bytes, CodingWindowsWorkerPersistedBasesV1],
    CodingWindowsWorkerHistoryCutoverRecordV1,
]:
    from .product_worker_windows_history_cutover_record import (
        CodingWindowsWorkerHistoryCutoverRecordV1,
    )

    return CodingWindowsWorkerHistoryCutoverRecordV1._decode_for_persisted_bases


_read_coding_windows_worker_persisted_bases_under_gc_guard = partial(
    _HISTORY_COMMANDS.read_persisted_under_guard,
    make_result=CodingWindowsWorkerPersistedBasesV1._from_retained_bytes,
    cutover_codec=lambda: _persisted_cutover_codec(),
)
_read_coding_windows_worker_persisted_bases = partial(
    _HISTORY_COMMANDS.capture_persisted,
    read_under_guard=_read_coding_windows_worker_persisted_bases_under_gc_guard,
)


def read_coding_windows_worker_persisted_bases(
    product: WindowsLocalWheelProductSessionOwner,
) -> CodingWindowsWorkerPersistedBasesV1:
    """Validate pre-cutover bases without accepting a cutover marker."""

    result, _ = _read_coding_windows_worker_persisted_bases(
        product, require_cutover=False
    )
    return result


def read_coding_windows_worker_persisted_cutover(
    product: WindowsLocalWheelProductSessionOwner,
) -> tuple[
    CodingWindowsWorkerHistoryCutoverRecordV1,
    CodingWindowsWorkerPersistedBasesV1,
]:
    """Validate a visible marker and bases together, without old journals."""

    result, marker = _read_coding_windows_worker_persisted_bases(
        product, require_cutover=True
    )
    if marker is None:
        raise ValueError("Windows Worker cutover marker is absent")
    return marker, result


__all__ = [
    "CodingWindowsWorkerPersistedBasesV1",
    "read_coding_windows_worker_persisted_bases",
    "read_coding_windows_worker_persisted_cutover",
]
