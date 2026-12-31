"""Compatibility exports for private_data.posix.expiry."""

from .private_data.posix.expiry import (
    CodingArchPrivateDataBackupExpiryOwner as CodingArchPrivateDataBackupExpiryOwner,
)
from .private_data.posix.expiry import (
    CodingArchPrivateDataBackupExpiryPlanV1 as CodingArchPrivateDataBackupExpiryPlanV1,
)
from .private_data.posix.expiry import _tombstone_name as _tombstone_name

__all__ = [
    "CodingArchPrivateDataBackupExpiryOwner",
    "CodingArchPrivateDataBackupExpiryPlanV1",
]
