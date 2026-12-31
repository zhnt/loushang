"""Read-only Windows Product preview of one Coding Arch private-data root.

This owner admits the current Arch shape: an Installation `sessions` directory,
hashed Session directories, and direct cache files. Other shapes need their own
Product admission before backup or deletion can consume them. Named data streams
on files and directories are refused; other Windows data dimensions and native
verification still need admission before this observation can authorize deletion.
"""

from __future__ import annotations

import re
from functools import partial
from pathlib import Path

from loushang.harness.package_product.private_data.custody import (
    WindowsPrivateDataTargetAccess,
)
from loushang.harness.package_product.private_data.installation import _ROOTS
from loushang.harness.package_product.private_data.installation import (
    coding_arch_installation_private_data_root as coding_arch_installation_private_data_root,
)
from loushang.harness.package_product.private_data.installation import (
    inspect_coding_windows_arch_installation_root as inspect_coding_windows_arch_installation_root,
)
from loushang.harness.package_product.private_data.snapshot import (
    _MAX_ENTRIES,
    _MAX_FILE_BYTES,
    _MAX_TOTAL_BYTES,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataMemberV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.resources.packages._private_tree_windows import (
    SIMPLE_WINDOWS_DIRECTORY_ATTRIBUTES,
    SIMPLE_WINDOWS_FILE_ATTRIBUTES,
    PrivateWindowsTreeIO,
)
from loushang.harness.resources.packages._private_tree_windows_observation import (
    PrivateWindowsTreeShape,
    capture_private_windows_tree,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities

_ROOT_DIRECTORY = "sessions"
_SESSION_NAME = re.compile(r"[0-9a-f]{64}\Z")


_native_io = PrivateWindowsTreeIO(
    label="Windows Coding Arch",
    backup_label="Coding Arch",
    simple_file_attributes=SIMPLE_WINDOWS_FILE_ATTRIBUTES,
    simple_directory_attributes=SIMPLE_WINDOWS_DIRECTORY_ATTRIBUTES,
    max_read_bytes=_MAX_FILE_BYTES,
    read_chunk_size=1024 * 1024,
    inherited_directory_depth=2,
    exact_directory_name=_ROOT_DIRECTORY,
)


def _absent_windows_target_snapshot(
    root: Path,
) -> CodingArchPrivateDataTargetSnapshotV1:
    return CodingArchPrivateDataTargetSnapshotV1.for_observed_root(root, None, ())


_capture_windows_target_snapshot = partial(
    capture_private_windows_tree,
    io=_native_io,
    make_shape=lambda: PrivateWindowsTreeShape(
        root_directory=_ROOT_DIRECTORY,
        child_names=_SESSION_NAME,
        invalid_child_message="Windows Coding Arch private-data Session is invalid",
        max_entries=_MAX_ENTRIES,
        max_file_bytes=_MAX_FILE_BYTES,
        max_total_bytes=_MAX_TOTAL_BYTES,
    ),
    make_member=CodingArchPrivateDataMemberV1,
    project_snapshot=CodingArchPrivateDataTargetSnapshotV1.for_observed_root,
)


_ARCH_TARGET_ACCESS = WindowsPrivateDataTargetAccess(
    roots=_ROOTS,
    label="Windows Coding Arch",
    inspect_root=inspect_coding_windows_arch_installation_root,
    capture=_capture_windows_target_snapshot,
    absent=_absent_windows_target_snapshot,
)
_bind_arch_private_data_product = _ARCH_TARGET_ACCESS.require_bound


_seen_exports: set[int] = set()
for _export in (
    _absent_windows_target_snapshot,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_preview", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_target"
)
