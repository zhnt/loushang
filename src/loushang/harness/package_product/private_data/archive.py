"""Shared native archive IO and manifest codec for Coding Arch."""

from __future__ import annotations

from loushang.harness.package_product._coding_windows_private_target import (
    _capture_windows_target_snapshot,
    _native_io,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    backup_manifest_codec,
)
from loushang.harness.plugin_management._private_data_backup_windows import (
    WindowsPrivateArchiveIO,
)

_archive_io = WindowsPrivateArchiveIO(
    _native_io,
    backup_manifest_codec(windows=True),
    lambda path, expected: _capture_windows_target_snapshot(
        path, expected_root=expected
    ),
)
