"""Read-only Coding Arch deletion records for a borrowed Windows root."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataDeletionEventV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    _deletion_receipt_id as _receipt_id,
)
from loushang.harness.plugin_management.private_data.deletion_windows import (
    WindowsDeletionHistory,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io,
)
from loushang.harness.sdk_surface import _restore_identity

_OWNER_ID = "coding.arch.private-data:windows-v1"
_EVENT_PREFIX = "arch-private-deletion-"


def windows_arch_deletion_receipt_id(
    plan: PluginPrivateDataDeletionPlanV1,
    confirmation: PluginPrivateDataDeletionConfirmationV1,
) -> str:
    if confirmation.plan_fingerprint != plan.fingerprint:
        raise ValueError("Windows Coding Arch deletion receipt is foreign")
    return _receipt_id(plan, confirmation)


_restore_identity(
    windows_arch_deletion_receipt_id,
    __name__,
    "loushang.coding.package_private_data_windows_deletion_journal",
    set(),
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchDeletionRecords(
    WindowsDeletionHistory[CodingArchPrivateDataDeletionEventV1]
):
    """Installation lineage may read deletion history but cannot append to it."""

    state_root: Path
    state_fd: int
    _active: bool = field(default=True, init=False, repr=False, compare=False)
    _label: ClassVar[str] = "Windows Coding Arch"
    _owner_id: ClassVar[str] = _OWNER_ID
    _event_prefix: ClassVar[str] = _EVENT_PREFIX
    _max_event_bytes: ClassVar[int]
    _max_events: ClassVar[int]
    _receipt_io: ClassVar[WindowsPrivateReceiptIO] = _receipt_io
    _event_type: ClassVar[type[CodingArchPrivateDataDeletionEventV1]] = (
        CodingArchPrivateDataDeletionEventV1
    )

    def _receipt_id(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> str:
        return windows_arch_deletion_receipt_id(plan, confirmation)
