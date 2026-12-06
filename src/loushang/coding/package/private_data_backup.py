"""Supply Coding's writer admission to the POSIX backup owner."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_posix_private_archive import (
    CodingArchPrivateDataBackupReadSource as CodingArchPrivateDataBackupReadSource,
)
from loushang.harness.package_product._coding_posix_private_archive import (
    _archive_codec as _archive_codec,
)
from loushang.harness.package_product._coding_posix_private_archive import (
    _ArchPrivateBackupStorage,
)
from loushang.harness.package_product._coding_posix_private_archive import (
    _private_io as _private_io,
)
from loushang.harness.package_product._coding_private_backup_records import (
    backup_parent as _backup_parent,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupReceiptV1,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner as PackageProductPosixFencedRuntimeOwner,
)

from .product_backup_types import require_coding_arch_backup_writer


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupOwner(_ArchPrivateBackupStorage):
    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner

    _require_writer = staticmethod(require_coding_arch_backup_writer)


__all__ = [
    "CodingArchPrivateDataBackupOwner",
    "CodingArchPrivateDataBackupReadSource",
    "CodingArchPrivateDataBackupReceiptV1",
]
