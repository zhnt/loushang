"""Product-bound Windows confirmation candidate for exact Arch data deletion.

Each acceptance is an immutable native private receipt. This owner issues no
deletion receipt and grants no filesystem deletion authority by itself.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    windows_private_data_read_descriptor,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.private_data_confirmation import (
    WindowsPrivateDataConfirmationCustody,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .installation_private_data import _ROOTS
from .legacy_windows_receipt import (
    _MAX_RECEIPT_BYTES as _MAX_RECEIPT_BYTES,
)
from .legacy_windows_receipt import (
    _receipt_io as _receipt_io,
)
from .private_data_windows_preview import (
    _ARCH_TARGET_ACCESS,
    _bind_arch_private_data_product,
)

_OWNER_ID = "coding.arch.private-data:windows-v1"
_MAX_CONFIRMATION_BYTES = 16 * 1024


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataConfirmationOwner(WindowsPrivateDataConfirmationCustody):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    _confirmation_label = "Windows Coding Arch"
    _confirmation_owner_id = _OWNER_ID
    _confirmation_max_bytes = _MAX_CONFIRMATION_BYTES
    _write_max_bytes = _MAX_RECEIPT_BYTES
    _confirmation_io = _receipt_io

    def __post_init__(self) -> None:
        _bind_arch_private_data_product(self.layout, self.product, require_state_for="confirmation")

    def plan_for(self, key: PluginInstallationKeyV1) -> PluginPrivateDataDeletionPlanV1:
        """Observe the exact current target without creating acceptance."""

        self._require_key(key)
        _ARCH_TARGET_ACCESS.require_bound(self.layout, self.product)
        target = _ARCH_TARGET_ACCESS.preview(self.layout, self.product, key)
        return PluginPrivateDataDeletionPlanV1(key, _OWNER_ID, target.target_id)

    def _hold_current_target(
        self, plan: PluginPrivateDataDeletionPlanV1
    ) -> AbstractContextManager[None]:
        return _ARCH_TARGET_ACCESS.hold_confirmation_target(self.layout, self.product, plan)

    def _confirmation_descriptor(self, *, read_only: bool) -> AbstractContextManager[object]:
        if read_only:
            return windows_private_data_read_descriptor(self.product)
        return self.product.epoch_runtime.borrow_product_state_root_descriptor()

    def _record_path(
        self, confirmation: PluginPrivateDataDeletionConfirmationV1
    ) -> Path:
        digest = sha256(
            b"loushang.coding-arch-windows-private-data-confirmation/v1\0"
            + confirmation.confirmation_id.encode("utf-8")
        ).hexdigest()
        return self.product.state_root / f"private-data-confirmation-{digest}.json"

    def _require_key(self, key: PluginInstallationKeyV1) -> None:
        _ROOTS.require_key(
            self.layout, key, changed="Windows Coding Arch confirmation Installation is foreign"
        )


__all__ = ["CodingWindowsArchPrivateDataConfirmationOwner"]
