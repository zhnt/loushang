"""Compatibility exports for private_data.posix.deletion."""

from .private_data.posix.deletion import (
    CodingArchPrivateDataDeletionOwner as CodingArchPrivateDataDeletionOwner,
)
from .private_data.posix.deletion import _tombstone_name as _tombstone_name

__all__ = ["CodingArchPrivateDataDeletionOwner"]
