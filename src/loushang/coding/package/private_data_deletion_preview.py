"""Read-only, fenced preview of Coding Arch Installation private data.

This preview grants no deletion authority. The eventual domain owner must
recapture the target under the same Product fence before a confirmed mutation.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_records import (
    PrivateDataMemberV1,
    PrivateDataTargetSnapshotV1,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages._private_tree_posix import (
    capture_private_tree,
    metadata_identity,
)

from .installation_private_data import (
    _bind_posix_arch_private_data,
    _posix_arch_private_data_fence,
    coding_arch_installation_private_data_root,
)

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


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataDeletionPreview:
    """Capture an exact target without creating files or authorizing deletion."""

    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        _bind_posix_arch_private_data(self.layout, self.product)

    def plan_for(self, key: PluginInstallationKeyV1) -> PluginPrivateDataDeletionPlanV1:
        target = self.snapshot_for(key)
        return PluginPrivateDataDeletionPlanV1(
            installation_key=key, owner_id=_OWNER_ID, target_id=target.target_id
        )

    def snapshot_for(
        self, key: PluginInstallationKeyV1
    ) -> CodingArchPrivateDataTargetSnapshotV1:
        root = coding_arch_installation_private_data_root(self.layout, key)
        with self._offline():
            return _capture_target_snapshot(
                root, private_base=self.layout.private_data_base
            )

    def _offline(self) -> AbstractContextManager[None]:
        return _posix_arch_private_data_fence(self.product)


def _capture_target_snapshot(
    root: Path, *, private_base: Path
) -> CodingArchPrivateDataTargetSnapshotV1:
    identity, members = capture_private_tree(
        root,
        private_base=private_base,
        label="Coding Arch",
        max_entries=_MAX_ENTRIES,
        max_file_bytes=_MAX_FILE_BYTES,
        max_total_bytes=_MAX_TOTAL_BYTES,
    )
    return CodingArchPrivateDataTargetSnapshotV1.for_observed_root(
        root,
        identity,
        tuple(
            CodingArchPrivateDataMemberV1(
                item.relative_path, item.kind, item.identity, item.content_sha256
            )
            for item in members
        ),
    )


__all__ = [
    "CodingArchPrivateDataDeletionPreview",
    "CodingArchPrivateDataMemberV1",
    "CodingArchPrivateDataTargetSnapshotV1",
]
