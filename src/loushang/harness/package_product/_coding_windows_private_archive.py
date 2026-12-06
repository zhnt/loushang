"""Native archival codec and expiry history for the deployed Arch format."""

from __future__ import annotations

from pathlib import Path

from loushang.harness.plugin_management._arch_private_data_records import (
    backup_manifest_codec,
)
from loushang.harness.plugin_management._private_data_backup_windows import (
    WindowsPrivateArchiveIO,
)
from loushang.harness.plugin_management._private_data_expiry import (
    PrivateDataBackupExpiryEventWire,
)

from ._coding_windows_private_target import _capture_windows_target_snapshot, _native_io

_archive_io = WindowsPrivateArchiveIO(
    _native_io,
    backup_manifest_codec(windows=True),
    lambda path, expected: _capture_windows_target_snapshot(
        path, expected_root=expected
    ),
)


def _read_expiry_history(
    state_root: Path, fd: int,
) -> tuple[tuple[PrivateDataBackupExpiryEventWire, ...], int | None]:
    from loushang.harness.package_product._coding_windows_private_expiry_journal import (
        CodingWindowsArchBackupExpiryTransaction,
    )

    return CodingWindowsArchBackupExpiryTransaction.read_history(state_root, fd)
