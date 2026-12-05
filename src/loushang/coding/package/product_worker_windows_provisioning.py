"""Fixed Windows Product custody for one LPAC Worker provisioning attempt.

This owner only stores the native bridge's exact attempt history. It grants no
Worker launch, native release approval, or recovery authority by itself.
"""

from __future__ import annotations

from loushang.harness.package_product._worker_windows_attempt import (
    WindowsProductWorkerProvisioningAccess,
)
from loushang.harness.worker._windows_provisioning_journal import (
    WindowsWorkerProvisioningStateJournal as WindowsWorkerProvisioningStateJournal,
)

from .product_worker_policy import coding_worker_session_scope_id
from .product_worker_windows_recovery_inventory import _HISTORY_INVENTORY


class CodingWindowsProductWorkerProvisioningStateStore(
    WindowsProductWorkerProvisioningAccess
):
    """Bind one exact LPAC attempt to the current Product state root."""

    _session_scope_id = staticmethod(coding_worker_session_scope_id)

    _histories = _HISTORY_INVENTORY


__all__ = [
    "CodingWindowsProductWorkerProvisioningStateStore",
]
