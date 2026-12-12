"""Read Windows Worker semantic bases without trusting retired source journals.

The checkpoint and all six immutable bases must agree before a later Product
owner can consider switching readers. This reader grants no cutover or deletion.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from loushang.harness.package_product._coding_windows_worker_c5_base import (
    CodingWindowsWorkerC5SemanticBaseV1,
)
from loushang.harness.package_product._coding_windows_worker_checkpoint import (
    _HISTORY_COMMANDS,
    CodingWindowsWorkerHistoryCheckpointV1,
)
from loushang.harness.package_product._coding_windows_worker_history_join import (
    CodingWindowsWorkerHistorySemanticJoinV1,
)
from loushang.harness.package_product._coding_windows_worker_launch_intent_base import (
    CodingWindowsWorkerLaunchIntentSemanticBaseV1,
)
from loushang.harness.package_product._coding_windows_worker_opt_in_base import (
    CodingWindowsWorkerOptInSemanticBaseV1,
)
from loushang.harness.package_product._coding_windows_worker_provisioning_base import (
    CodingWindowsWorkerNativeProvisioningSemanticBaseV1,
)
from loushang.harness.package_product._coding_windows_worker_receipt_base import (
    CodingWindowsWorkerReceiptSemanticBaseV1,
)
from loushang.harness.package_product._coding_windows_worker_supervisor_base import (
    CodingWindowsWorkerSupervisorSemanticBaseV1,
)
from loushang.harness.package_product._windows_worker_history import (
    WindowsProductWorkerHistoryCommands,
    WindowsWorkerPersistedHistory,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._windows_persisted import (
    _WindowsPersistedBasesMethods,
)

if TYPE_CHECKING:
    from loushang.harness.package_product._coding_windows_worker_history_cutover_record import (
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
    from loushang.harness.package_product._coding_windows_worker_history_cutover_record import (
        CodingWindowsWorkerHistoryCutoverRecordV1,
    )

    return CodingWindowsWorkerHistoryCutoverRecordV1._decode_for_persisted_bases


def bind_windows_worker_persisted_history(
    commands: WindowsProductWorkerHistoryCommands[Any, Any, Any, CodingWindowsWorkerHistoryCheckpointV1],
) -> WindowsWorkerPersistedHistory[
    CodingWindowsWorkerHistoryCheckpointV1,
    CodingWindowsWorkerPersistedBasesV1,
    CodingWindowsWorkerHistoryCutoverRecordV1,
]:
    return WindowsWorkerPersistedHistory(
        commands,
        make_result=CodingWindowsWorkerPersistedBasesV1._from_retained_bytes,
        cutover_codec=_persisted_cutover_codec,
    )


_restore_identity(
    CodingWindowsWorkerPersistedBasesV1, __name__, "loushang.coding.package_product_worker_windows_persisted_bases", set()
)


_PERSISTED_HISTORY = bind_windows_worker_persisted_history(_HISTORY_COMMANDS)
