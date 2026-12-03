"""Independent retained backup owner for one Coding Arch Installation.

The archive is a private immutable file tree with its own manifest. It never
deletes source data or expires backups, and Package removal/GC cannot infer
retention from their own receipts.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import partial

from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
)
from loushang.coding.plugin_manager.lifecycle import (
    prepare_coding_plugin_private_tree as _prepare_private_tree,
)
from loushang.harness.package_product._legacy_runtime import matches_epoch_layout
from loushang.harness.package_product._private_data_custody import (
    PosixProductBackupOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.application import (
    PluginBackupRetentionSnapshotV1,
)
from loushang.harness.resources.packages._private_tree_posix import PrivatePosixTreeIO
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)

from .epoch_layout import resolve_coding_package_epoch_layout
from .installation_private_data import (
    _ROOTS,
    coding_arch_workspace_installation_key,
)
from .private_data_backup_records import (
    CodingArchPrivateDataBackupReceiptV1,
    backup_manifest_codec,
)
from .private_data_backup_records import backup_parent as _backup_parent
from .private_data_deletion_preview import _MAX_TOTAL_BYTES as _MAX_READ_BYTES
from .private_data_deletion_preview import (
    CodingArchPrivateDataTargetSnapshotV1,
    _capture_target_snapshot,
)
from .product_backup_types import require_coding_arch_backup_writer

_private_io = PrivatePosixTreeIO("Coding Arch", _MAX_READ_BYTES)


_archive_codec = backup_manifest_codec(windows=False)
_verify_backup = partial(_ROOTS.verify_posix_backup, io=_private_io, codec=_archive_codec)


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupReadSource:
    """Read-only Product projection of verified per-Installation backups."""

    layout: CodingPluginLifecycleStateLayout
    epoch_runtime: PackageProductPosixFencedRuntimeOwner

    def __post_init__(self) -> None:
        if os.name != "posix":
            raise RuntimeError("Coding Arch POSIX backup source is unavailable")
        epoch = resolve_coding_package_epoch_layout(self.layout)
        if not isinstance(
            self.epoch_runtime, PackageProductPosixFencedRuntimeOwner
        ) or not matches_epoch_layout(self.epoch_runtime, epoch):
            raise ValueError("Coding Arch backup Product authority changed")

    def snapshot(self) -> PluginBackupRetentionSnapshotV1:
        from .private_data_backup_expiry_journal import (
            CodingArchPrivateDataBackupExpiryJournal,
        )
        from .private_data_backup_expiry_records import _RETENTION

        return _RETENTION.read_posix(
            self.epoch_runtime, self.layout,
            installation_key=coding_arch_workspace_installation_key,
            parent_for=partial(_backup_parent, self.layout),
            read_expiry=lambda root: CodingArchPrivateDataBackupExpiryJournal(root).events(),
            io=_private_io,
            codec=_archive_codec,
            label="Coding Arch",
        )


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupOwner(
    PosixProductBackupOwner[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner

    _roots = _ROOTS
    _io = _private_io
    _codec = _archive_codec
    _capture_target = staticmethod(_capture_target_snapshot)
    _prepare_tree = staticmethod(_prepare_private_tree)
    _require_writer = staticmethod(require_coding_arch_backup_writer)
    _read_source = CodingArchPrivateDataBackupReadSource


__all__ = [
    "CodingArchPrivateDataBackupOwner",
    "CodingArchPrivateDataBackupReadSource",
    "CodingArchPrivateDataBackupReceiptV1",
]
