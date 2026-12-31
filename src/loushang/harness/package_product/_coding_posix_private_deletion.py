"""Compatibility exports for private_data.posix.deletion."""

from .private_data.posix import deletion as _impl
from .private_data.posix.deletion import __all__ as __all__

CodingArchPrivateDataDeletionOwner = _impl.CodingArchPrivateDataDeletionOwner
_tombstone_name = _impl._tombstone_name
