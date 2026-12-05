"""Bounded metadata for one immutable Windows Arch backup archive."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from loushang.harness.plugin_management._private_data_records import (
    WindowsPrivateArchiveSnapshotRecord,
)

from .private_data_deletion_preview import (
    CodingArchPrivateDataMemberV1,
    CodingArchPrivateDataTargetSnapshotV1,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupArchiveSnapshotV1(
    WindowsPrivateArchiveSnapshotRecord[CodingArchPrivateDataMemberV1]
):
    """Archive root plus a full 4096-member files snapshot and manifest."""

    label: ClassVar[str] = "Windows Coding Arch"
    fingerprint_domain: ClassVar[bytes] = (
        b"loushang.coding-arch-windows-backup-archive/v1\0"
    )
    root_path_digest: str
    root_identity: tuple[int, int, int, int, int]
    files: CodingArchPrivateDataTargetSnapshotV1
    manifest: CodingArchPrivateDataMemberV1

    @classmethod
    def _archive_files_type(cls) -> type[CodingArchPrivateDataTargetSnapshotV1]:
        return CodingArchPrivateDataTargetSnapshotV1

    @classmethod
    def _archive_manifest_type(cls) -> type[CodingArchPrivateDataMemberV1]:
        return CodingArchPrivateDataMemberV1


__all__ = [
    "CodingWindowsArchBackupArchiveSnapshotV1",
]
