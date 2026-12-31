"""Compatibility exports for private_data.windows.archive."""

from .private_data.windows import archive as _impl

CodingWindowsArchPrivateDataBackupOwner = _impl.CodingWindowsArchPrivateDataBackupOwner
_ARCH_TARGET_ACCESS = _impl._ARCH_TARGET_ACCESS
_archive_io = _impl._archive_io
_native_io = _impl._native_io
_read_expiry_history = _impl._read_expiry_history
