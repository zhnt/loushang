"""Compatibility exports for private_data.posix.expiry."""

from .private_data.posix import expiry as _impl
from .private_data.posix.expiry import __all__ as __all__

CodingArchPrivateDataBackupExpiryOwner = _impl.CodingArchPrivateDataBackupExpiryOwner
CodingArchPrivateDataBackupExpiryPlanV1 = _impl.CodingArchPrivateDataBackupExpiryPlanV1
_tombstone_name = _impl._tombstone_name
