"""Platform-neutral identity and receipt for one Coding Arch backup."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.plugin_management._private_data_records import (
    PRIVATE_DATA_INSTALLATION_KEY_FIELD,
)
from loushang.harness.plugin_management.private_data_backup import (
    PrivateArchiveManifestCodec,
    PrivateDataBackupReceiptWire,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .installation_private_data import coding_arch_installation_private_data_root
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1

_PLUGIN_ID = "coding.arch.default"
_RECEIPT_PREFIX = "arch-backup:"


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupReceiptV1(PrivateDataBackupReceiptWire):
    installation_key: PluginInstallationKeyV1
    source_target_id: str
    backup_id: str
    file_count: int
    byte_count: int
    receipt_id: str
    receipt_version: int = 1

    _plugin_id = _PLUGIN_ID
    _label = "Coding Arch"
    _backup_domain = b"loushang.coding-arch-private-data-backup/v1\0"
    _receipt_prefix = _RECEIPT_PREFIX
    _invalid_fields = "Coding Arch backup receipt fields are invalid"


def backup_parent(
    layout: CodingPluginLifecycleStateLayout, key: PluginInstallationKeyV1
) -> Path:
    installation_id = coding_arch_installation_private_data_root(layout, key).name
    return layout.package_root / "installation-backups" / installation_id


def backup_id(
    key: PluginInstallationKeyV1, target: CodingArchPrivateDataTargetSnapshotV1
) -> str:
    return CodingArchPrivateDataBackupReceiptV1._backup_id_for(key, target)


def backup_manifest_codec(
    *, windows: bool
) -> PrivateArchiveManifestCodec[
    CodingArchPrivateDataTargetSnapshotV1, CodingArchPrivateDataBackupReceiptV1
]:
    return PrivateArchiveManifestCodec(
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
        windows=windows,
    )


_RETENTION_REVISION_DOMAIN = b"loushang.coding-arch-backup-retention/v1\0"
_RETENTION_REVISION_PREFIX = "coding-arch-backup:"


_SCHEMA_BACKUP_RECEIPT_V1 = CodingArchPrivateDataBackupReceiptV1._bind_wire_schema(
    PRIVATE_DATA_INSTALLATION_KEY_FIELD,
)

__all__ = [
    "CodingArchPrivateDataBackupReceiptV1",
    "backup_id",
    "backup_parent",
]
