"""Compatibility exports for private_data.backup_records."""

from .private_data import backup_records as _impl
from .private_data.backup_records import __all__ as __all__

CodingArchPrivateDataBackupReceiptV1 = _impl.CodingArchPrivateDataBackupReceiptV1
_PLUGIN_ID = _impl._PLUGIN_ID
_RECEIPT_PREFIX = _impl._RECEIPT_PREFIX
backup_id = _impl.backup_id
backup_manifest_codec = _impl.backup_manifest_codec
backup_parent = _impl.backup_parent
