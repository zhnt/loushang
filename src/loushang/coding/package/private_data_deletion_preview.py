"""Coding Arch private-data snapshot format and capture policy."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import ClassVar

from loushang.harness.package_product._private_data_custody import (
    capture_posix_private_target,
)
from loushang.harness.plugin_management._private_data_records import (
    PrivateDataMemberV1,
    PrivateDataTargetSnapshotV1,
)
from loushang.harness.resources.packages._private_tree_posix import metadata_identity

_OWNER_ID = "coding.arch.private-data:posix-v1"
_MAX_ENTRIES = 4096
_MAX_FILE_BYTES = 16 * 1024 * 1024
_MAX_TOTAL_BYTES = 64 * 1024 * 1024
_identity = metadata_identity


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataMemberV1(PrivateDataMemberV1):
    label: ClassVar[str] = "Coding Arch"


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataTargetSnapshotV1(
    PrivateDataTargetSnapshotV1[CodingArchPrivateDataMemberV1]
):
    label: ClassVar[str] = "Coding Arch"
    max_entries: ClassVar[int] = _MAX_ENTRIES
    fingerprint_domain: ClassVar[bytes] = (
        b"loushang.coding-arch-private-data-preview/v1\0"
    )
    members: tuple[CodingArchPrivateDataMemberV1, ...]

    @classmethod
    def member_from_dict(cls, value: object) -> CodingArchPrivateDataMemberV1:
        return CodingArchPrivateDataMemberV1.from_dict(value)


_capture_target_snapshot = partial(
    capture_posix_private_target,
    label="Coding Arch",
    max_entries=_MAX_ENTRIES,
    max_file_bytes=_MAX_FILE_BYTES,
    max_total_bytes=_MAX_TOTAL_BYTES,
    member_type=CodingArchPrivateDataMemberV1,
    project=CodingArchPrivateDataTargetSnapshotV1.for_observed_root,
)


__all__ = [
    "CodingArchPrivateDataMemberV1",
    "CodingArchPrivateDataTargetSnapshotV1",
]
