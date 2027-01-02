"""Read Windows Worker semantic bases without trusting retired source journals.

The checkpoint and all six immutable bases must agree before a later Product
owner can consider switching readers. This reader grants no cutover or deletion.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from loushang.harness.package_product.worker.windows.c5_base import (
    CodingWindowsWorkerC5SemanticBaseV1 as CodingWindowsWorkerC5SemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.checkpoint import (
    _HISTORY_COMMANDS,
)
from loushang.harness.package_product.worker.windows.checkpoint import (
    CodingWindowsWorkerHistoryCheckpointV1 as CodingWindowsWorkerHistoryCheckpointV1,
)
from loushang.harness.package_product.worker.windows.history import (
    WindowsProductWorkerHistoryCommands,
    WindowsWorkerPersistedHistory,
)
from loushang.harness.package_product.worker.windows.history_join import (
    CodingWindowsWorkerHistorySemanticJoinV1 as CodingWindowsWorkerHistorySemanticJoinV1,
)
from loushang.harness.package_product.worker.windows.launch_intent_base import (
    CodingWindowsWorkerLaunchIntentSemanticBaseV1 as CodingWindowsWorkerLaunchIntentSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.opt_in_base import (
    CodingWindowsWorkerOptInSemanticBaseV1 as CodingWindowsWorkerOptInSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.provisioning_base import (
    CodingWindowsWorkerNativeProvisioningSemanticBaseV1 as CodingWindowsWorkerNativeProvisioningSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.receipt_base import (
    CodingWindowsWorkerReceiptSemanticBaseV1 as CodingWindowsWorkerReceiptSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.supervisor_base import (
    CodingWindowsWorkerSupervisorSemanticBaseV1 as CodingWindowsWorkerSupervisorSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows_bases import (
    CodingWindowsWorkerPersistedBasesV1 as CodingWindowsWorkerPersistedBasesV1,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.package_product.worker.windows.history_cutover_record import (
        CodingWindowsWorkerHistoryCutoverRecordV1,
    )


def _persisted_cutover_codec() -> Callable[
    [bytes, CodingWindowsWorkerPersistedBasesV1],
    CodingWindowsWorkerHistoryCutoverRecordV1,
]:
    from loushang.harness.package_product.worker.windows.history_cutover_record import (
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


_PERSISTED_HISTORY = bind_windows_worker_persisted_history(_HISTORY_COMMANDS)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_persisted_bases"
)
