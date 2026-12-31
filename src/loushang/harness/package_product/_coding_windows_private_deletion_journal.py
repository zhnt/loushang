"""Compatibility exports for private_data.windows.deletion_journal."""

from .private_data.windows.deletion_journal import _EVENT_PREFIX as _EVENT_PREFIX
from .private_data.windows.deletion_journal import _OWNER_ID as _OWNER_ID
from .private_data.windows.deletion_journal import (
    CodingWindowsArchPrivateDataConfirmationOwner as CodingWindowsArchPrivateDataConfirmationOwner,
)
from .private_data.windows.deletion_journal import (
    CodingWindowsArchPrivateDataDeletionJournal as CodingWindowsArchPrivateDataDeletionJournal,
)
from .private_data.windows.deletion_journal import (
    CodingWindowsArchPrivateDataDeletionTransaction as CodingWindowsArchPrivateDataDeletionTransaction,
)
from .private_data.windows.deletion_journal import (
    _capture_windows_target_snapshot as _capture_windows_target_snapshot,
)
from .private_data.windows.deletion_journal import _native_io as _native_io
from .private_data.windows.deletion_journal import _tombstone_name as _tombstone_name
from .private_data.windows.deletion_journal import (
    _windows_root_lineage as _windows_root_lineage,
)
from .private_data.windows.deletion_journal import (
    windows_arch_deletion_receipt_id as windows_arch_deletion_receipt_id,
)

__all__ = [
    "CodingWindowsArchPrivateDataDeletionJournal",
    "CodingWindowsArchPrivateDataDeletionTransaction",
    "windows_arch_deletion_receipt_id",
]
