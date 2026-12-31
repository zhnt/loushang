"""Compatibility exports for private_data.windows.confirmation."""

from .private_data.windows.confirmation import (
    _ARCH_TARGET_ACCESS as _ARCH_TARGET_ACCESS,
)
from .private_data.windows.confirmation import _MAX_RECEIPT_BYTES as _MAX_RECEIPT_BYTES
from .private_data.windows.confirmation import _OWNER_ID as _OWNER_ID
from .private_data.windows.confirmation import (
    CodingWindowsArchPrivateDataConfirmationOwner as CodingWindowsArchPrivateDataConfirmationOwner,
)
from .private_data.windows.confirmation import _receipt_io as _receipt_io

__all__ = ["CodingWindowsArchPrivateDataConfirmationOwner"]
