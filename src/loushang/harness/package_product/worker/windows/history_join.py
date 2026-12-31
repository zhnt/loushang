"""Read-only cross-ledger review before a Windows Worker history checkpoint.

The Product source reader has already proved runtime quiescence, GC guard, and
settlement. This review binds each independently typed base to that same read.
It is not a cutover owner, a writer switch, or deletion authority.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product.worker.windows.c5_base import (
    CodingWindowsWorkerC5SemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
)
from loushang.harness.package_product.worker.windows.history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1 as CodingWindowsWorkerHistorySemanticReadV1,
)
from loushang.harness.package_product.worker.windows.launch_intent_base import (
    CodingWindowsWorkerLaunchIntentSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.opt_in_base import (
    CodingWindowsWorkerOptInSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.provisioning_base import (
    CodingWindowsWorkerNativeProvisioningSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.receipt_base import (
    CodingWindowsWorkerReceiptSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.supervisor_base import (
    CodingWindowsWorkerSupervisorSemanticBaseV1,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.worker.history._windows_history_join import (
    _WindowsHistoryJoinMethods,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerHistorySemanticJoinV1(_WindowsHistoryJoinMethods):
    _preparation_type = CodingWindowsWorkerHistoryPreparationV1
    """One source-bound, no-effect agreement of the six retained ledgers."""

    _opt_in_type = CodingWindowsWorkerOptInSemanticBaseV1
    _receipt_type = CodingWindowsWorkerReceiptSemanticBaseV1
    _supervisor_type = CodingWindowsWorkerSupervisorSemanticBaseV1
    _c5_type = CodingWindowsWorkerC5SemanticBaseV1
    _launch_intent_type = CodingWindowsWorkerLaunchIntentSemanticBaseV1
    _provisioning_type = CodingWindowsWorkerNativeProvisioningSemanticBaseV1

    opt_in: CodingWindowsWorkerOptInSemanticBaseV1
    receipt: CodingWindowsWorkerReceiptSemanticBaseV1
    supervisor: CodingWindowsWorkerSupervisorSemanticBaseV1
    c5: CodingWindowsWorkerC5SemanticBaseV1
    launch_intent: CodingWindowsWorkerLaunchIntentSemanticBaseV1
    native_provisioning: CodingWindowsWorkerNativeProvisioningSemanticBaseV1


__all__ = ["CodingWindowsWorkerHistorySemanticJoinV1"]


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_history_join"
)
