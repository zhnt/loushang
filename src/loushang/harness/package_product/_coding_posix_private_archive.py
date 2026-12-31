"""Compatibility exports for private_data.posix.archive."""

from .private_data.posix import archive as _impl

CodingArchPrivateDataBackupOwner = _impl.CodingArchPrivateDataBackupOwner
CodingArchPrivateDataBackupReadSource = _impl.CodingArchPrivateDataBackupReadSource
CodingArchPrivateDataBackupReceiptV1 = _impl.CodingArchPrivateDataBackupReceiptV1
_ArchPrivateBackupStorage = _impl._ArchPrivateBackupStorage
_archive_codec = _impl._archive_codec
_private_io = _impl._private_io
