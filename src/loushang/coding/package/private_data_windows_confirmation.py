"""Product-bound Windows confirmation candidate for exact Arch data deletion.

Each acceptance is an immutable native private receipt. This owner issues no
deletion receipt and grants no filesystem deletion authority by itself.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    WindowsProductDeletionConfirmation,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .legacy_windows_receipt import (
    _MAX_RECEIPT_BYTES as _MAX_RECEIPT_BYTES,
)
from .legacy_windows_receipt import (
    _receipt_io as _receipt_io,
)
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_windows_preview import (
    _ARCH_TARGET_ACCESS,
    _bind_arch_private_data_product,
)

_OWNER_ID = "coding.arch.private-data:windows-v1"
_MAX_CONFIRMATION_BYTES = 16 * 1024


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataConfirmationOwner(
    WindowsProductDeletionConfirmation[
        CodingPluginLifecycleStateLayout, CodingArchPrivateDataTargetSnapshotV1
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    _confirmation_label = "Windows Coding Arch"
    _confirmation_owner_id = _OWNER_ID
    _confirmation_domain = b"loushang.coding-arch-windows-private-data-confirmation/v1\0"
    _confirmation_max_bytes = _MAX_CONFIRMATION_BYTES
    _write_max_bytes = _MAX_RECEIPT_BYTES
    _confirmation_io = _receipt_io
    _targets = _ARCH_TARGET_ACCESS

    def __post_init__(self) -> None:
        _bind_arch_private_data_product(self.layout, self.product, require_state_for="confirmation")

    def plan_for(self, key: PluginInstallationKeyV1) -> PluginPrivateDataDeletionPlanV1:
        """Observe the exact current target without creating acceptance."""

        return self._plan_for(key)


__all__ = ["CodingWindowsArchPrivateDataConfirmationOwner"]
