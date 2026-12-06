"""Coding Arch private-data snapshot format and capture policy."""

from __future__ import annotations

from functools import partial

from loushang.harness.package_product._private_data_custody import (
    capture_posix_private_target,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    ARCH_SNAPSHOT_MAX_ENTRIES as _MAX_ENTRIES,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    ClassVar as ClassVar,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataMemberV1 as CodingArchPrivateDataMemberV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataTargetSnapshotV1 as CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.resources.packages._private_tree_posix import metadata_identity

_OWNER_ID = "coding.arch.private-data:posix-v1"
_MAX_FILE_BYTES = 16 * 1024 * 1024
_MAX_TOTAL_BYTES = 64 * 1024 * 1024
_identity = metadata_identity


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
