"""Native, Product-bound Windows Arch private-data deletion event candidate.

One immutable private receipt records each phase. The Product's cross-process
offline gate covers the entire transaction, including future filesystem work.
An unpublished or malformed next event remains visible as recovery debt.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    windows_private_data_mutation_transaction,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_deletion_windows import (
    WindowsPrivateDeletionTransaction,
    require_windows_private_data_removal,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages._private_tree_windows import (
    PrivateWindowsTreeIO,
)

from .installation_private_data import (
    _windows_root_lineage,
    coding_arch_installation_private_data_root,
    inspect_coding_windows_arch_installation_root,
)
from .legacy_windows_receipt import _receipt_io
from .private_data_deletion_journal import (
    CodingArchPrivateDataDeletionEventV1,
    _receipt_id,
)
from .private_data_deletion_journal import _tombstone_name as _tombstone_name
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_windows_confirmation import (
    CodingWindowsArchPrivateDataConfirmationOwner,
)
from .private_data_windows_preview import (
    CodingWindowsArchPrivateDataReadPreview,
    _absent_windows_target_snapshot,
    _capture_windows_target_snapshot,
    _native_io,
)

_EVENT_PREFIX = "arch-private-deletion-"
_MAX_EVENT_BYTES = 4 * 1024 * 1024
_MAX_EVENTS = 4096
_OWNER_ID = "coding.arch.private-data:windows-v1"


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataDeletionJournal:
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        preview = CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)
        preview._require_product_state_root("deletion")

    def transaction(self) -> AbstractContextManager[CodingWindowsArchPrivateDataDeletionTransaction]:
        """Hold one offline Product gate from start through physical effects."""

        return windows_private_data_mutation_transaction(
            self.product,
            lambda fd: CodingWindowsArchPrivateDataDeletionTransaction(
                self.product.state_root,
                fd,
                CodingWindowsArchPrivateDataConfirmationOwner(self.layout, self.product),
            ),
            active_message="Windows Coding Arch deletion runtime is active",
        )


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataDeletionTransaction(
    WindowsPrivateDeletionTransaction[
        CodingArchPrivateDataTargetSnapshotV1, CodingArchPrivateDataDeletionEventV1
    ]
):
    state_root: Path
    state_fd: int
    confirmations: CodingWindowsArchPrivateDataConfirmationOwner | None = None
    _active: bool = field(default=True, init=False, repr=False, compare=False)
    _label: ClassVar[str] = "Windows Coding Arch"
    _owner_id: ClassVar[str] = _OWNER_ID
    _event_prefix: ClassVar[str] = _EVENT_PREFIX
    _max_event_bytes: ClassVar[int] = _MAX_EVENT_BYTES
    _max_events: ClassVar[int] = _MAX_EVENTS
    _receipt_io: ClassVar[WindowsPrivateReceiptIO] = _receipt_io
    _tree_io: ClassVar[PrivateWindowsTreeIO] = _native_io
    _tombstone_name = staticmethod(_tombstone_name)
    _absent_target = staticmethod(_absent_windows_target_snapshot)
    _root_lineage = _windows_root_lineage
    _event_type: ClassVar[type[CodingArchPrivateDataDeletionEventV1]] = (
        CodingArchPrivateDataDeletionEventV1
    )
    _target_type: ClassVar[type[CodingArchPrivateDataTargetSnapshotV1]] = (
        CodingArchPrivateDataTargetSnapshotV1
    )

    def _capture_tree(
        self, root: Path, *, expected_root: tuple[int, int]
    ) -> CodingArchPrivateDataTargetSnapshotV1:
        return _capture_windows_target_snapshot(root, expected_root=expected_root)

    def _domain(self) -> _CodingWindowsDeletionDomain:
        owner = self.confirmations
        if owner is None:
            raise ValueError("Windows Coding Arch deletion Product owner is absent")
        return _CodingWindowsDeletionDomain(owner)

    def _receipt_id(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> str:
        return windows_arch_deletion_receipt_id(plan, confirmation)

    def _require_confirmation(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> None:
        owner = self.confirmations
        if owner is None or owner.is_confirmed(plan, confirmation) is not True:
            raise ValueError("Windows Coding Arch deletion confirmation is missing")


@dataclass(frozen=True, slots=True)
class _CodingWindowsDeletionDomain:
    owner: CodingWindowsArchPrivateDataConfirmationOwner

    def require_removed(self, key: PluginInstallationKeyV1) -> None:
        require_windows_private_data_removal(
            self.owner.product.desired_state.snapshot(), key,
            error="Windows Coding Arch deletion requires Product removal",
        )

    def root_for(self, key: PluginInstallationKeyV1) -> Path:
        return coding_arch_installation_private_data_root(self.owner.layout, key)

    @property
    def state_root(self) -> Path:
        return self.owner.product.state_root

    @property
    def package_root(self) -> Path:
        return self.owner.layout.package_root

    def inspect_bound_root(self, key: PluginInstallationKeyV1) -> tuple[int, int] | None:
        return inspect_coding_windows_arch_installation_root(
            self.owner.layout, key, state_root=self.state_root
        )


def windows_arch_deletion_receipt_id(
    plan: PluginPrivateDataDeletionPlanV1,
    confirmation: PluginPrivateDataDeletionConfirmationV1,
) -> str:
    if confirmation.plan_fingerprint != plan.fingerprint:
        raise ValueError("Windows Coding Arch deletion receipt is foreign")
    return _receipt_id(plan, confirmation)


__all__ = [
    "CodingWindowsArchPrivateDataDeletionJournal",
    "CodingWindowsArchPrivateDataDeletionTransaction",
    "windows_arch_deletion_receipt_id",
]
