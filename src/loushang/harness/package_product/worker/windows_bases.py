"""Frozen Windows history checkpoint and six retained semantic bases."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_windows_worker_c5_base import (
    CodingWindowsWorkerC5SemanticBaseV1,
)
from loushang.harness.package_product._coding_windows_worker_checkpoint import (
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
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._windows_persisted import (
    _WindowsPersistedBasesMethods,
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


_restore_identity(
    CodingWindowsWorkerPersistedBasesV1,
    __name__,
    "loushang.coding.package_product_worker_windows_persisted_bases",
    set(),
)
