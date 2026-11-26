"""Product-bound Windows confirmation candidate for exact Arch data deletion.

Each acceptance is an immutable native private receipt. This owner issues no
deletion receipt and grants no filesystem deletion authority by itself.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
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

from .installation_private_data import (
    coding_arch_installation_private_data_root as coding_arch_installation_private_data_root,
)
from .legacy_windows_receipt import (
    _MAX_RECEIPT_BYTES as _MAX_RECEIPT_BYTES,
)
from .legacy_windows_receipt import (
    _receipt_io as _receipt_io,
)
from .private_data_windows_preview import (
    CodingWindowsArchPrivateDataReadPreview,
    _read_bound_target,
)

_OWNER_ID = "coding.arch.private-data:windows-v1"
_MAX_CONFIRMATION_BYTES = 16 * 1024


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataConfirmationOwner(WindowsPrivateDataConfirmationCustody):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    _confirmation_label = "Windows Coding Arch"
    _confirmation_max_bytes = _MAX_CONFIRMATION_BYTES
    _write_max_bytes = _MAX_RECEIPT_BYTES
    _confirmation_io = _receipt_io

    def __post_init__(self) -> None:
        preview = CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)
        preview._require_product_state_root("confirmation")

    def plan_for(self, key: PluginInstallationKeyV1) -> PluginPrivateDataDeletionPlanV1:
        """Observe the exact current target without creating acceptance."""

        self._require_key(key)
        preview = CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)
        target = preview.snapshot_for(key)
        return PluginPrivateDataDeletionPlanV1(key, _OWNER_ID, target.target_id)

    @contextmanager
    def _hold_current_target(self, plan: PluginPrivateDataDeletionPlanV1) -> Iterator[None]:
        preview = CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)
        with preview._offline():
            key = plan.installation_key
            state = self.product.desired_state.snapshot().installation(key)
            if state.latest_instance_revision_ref is None:
                raise ValueError("Windows Coding Arch Installation has no Product history")
            root = coding_arch_installation_private_data_root(self.layout, key)
            _read_bound_target(
                self.layout, key, root, state_root=lambda: self.product.state_root,
                expected_target_id=plan.target_id,
                changed="Windows Coding Arch confirmation plan is stale",
            )
            yield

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
        if (
            not isinstance(key, PluginInstallationKeyV1)
            or key.product_id != "coding"
            or key.installation_scope != "workspace"
            or key.scope_id != self.layout.scope_id
            or key.plugin_id != "coding.arch.default"
        ):
            raise ValueError("Windows Coding Arch confirmation Installation is foreign")

    def _require_plan(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> None:
        if (
            not isinstance(plan, PluginPrivateDataDeletionPlanV1)
            or not isinstance(confirmation, PluginPrivateDataDeletionConfirmationV1)
            or plan.owner_id != _OWNER_ID
            or len(plan.target_id) > 80
            or len(confirmation.confirmation_id.encode("utf-8")) > 256
            or confirmation.plan_fingerprint != plan.fingerprint
        ):
            raise ValueError("Windows Coding Arch confirmation plan is invalid")
        self._require_key(plan.installation_key)


__all__ = ["CodingWindowsArchPrivateDataConfirmationOwner"]
