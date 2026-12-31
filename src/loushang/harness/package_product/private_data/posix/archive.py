"""Independent retained backup owner for one Coding Arch Installation.

The archive is a private immutable file tree with its own manifest. It never
deletes source data or expires backups, and Package removal/GC cannot infer
retention from their own receipts.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_package_layout import (
    prepare_coding_plugin_private_tree as _prepare_private_tree,
)
from loushang.harness.package_product.private_data.coding_topology import (
    require_coding_arch_backup_writer,
)
from loushang.harness.package_product.private_data.installation import _ROOTS
from loushang.harness.package_product.private_data.posix.owners import (
    PosixProductBackupOwner,
    PosixProductBackupReadSource,
)
from loushang.harness.package_product.private_data.retention import _RETENTION
from loushang.harness.package_product.private_data.snapshot import (
    _MAX_TOTAL_BYTES as _MAX_READ_BYTES,
)
from loushang.harness.package_product.private_data.snapshot import (
    _capture_target_snapshot,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupReceiptV1 as CodingArchPrivateDataBackupReceiptV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataTargetSnapshotV1,
    backup_manifest_codec,
    read_arch_private_data_expiry_events,
)
from loushang.harness.resources.packages._private_tree_posix import PrivatePosixTreeIO
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_module_identities

_private_io = PrivatePosixTreeIO("Coding Arch", _MAX_READ_BYTES)


_archive_codec = backup_manifest_codec(windows=False)


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupReadSource(
    PosixProductBackupReadSource[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
    ]
):
    """Read-only Product projection of verified per-Installation backups."""

    layout: CodingPluginLifecycleStateLayout
    epoch_runtime: PackageProductPosixFencedRuntimeOwner

    _roots = _ROOTS
    _retention = _RETENTION
    _archive_io = _private_io
    _archive_codec = _archive_codec
    _expiry_events = staticmethod(read_arch_private_data_expiry_events)


class _ArchPrivateBackupStorage(
    PosixProductBackupOwner[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
    ]
):
    """Shared storage for the deployed POSIX archive format."""

    __slots__ = ()
    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner

    _roots = _ROOTS
    _io = _private_io
    _codec = _archive_codec
    _capture_target = staticmethod(_capture_target_snapshot)
    _prepare_tree = staticmethod(_prepare_private_tree)
    _read_source = CodingArchPrivateDataBackupReadSource


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupOwner(_ArchPrivateBackupStorage):
    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner

    _require_writer = staticmethod(require_coding_arch_backup_writer)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_posix_private_archive"
)
