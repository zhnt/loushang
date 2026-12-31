"""Compatibility exports for private_data.posix.deletion_journal."""

from .private_data.posix.deletion_journal import (
    CodingArchPrivateDataDeletionEventV1 as CodingArchPrivateDataDeletionEventV1,
)
from .private_data.posix.deletion_journal import (
    CodingArchPrivateDataDeletionJournal as CodingArchPrivateDataDeletionJournal,
)
from .private_data.posix.deletion_journal import (
    PluginPrivateDataDeletionConfirmationV1 as PluginPrivateDataDeletionConfirmationV1,
)
from .private_data.posix.deletion_journal import (
    PluginPrivateDataDeletionPlanV1 as PluginPrivateDataDeletionPlanV1,
)
from .private_data.posix.deletion_journal import _tombstone_name as _tombstone_name

__all__ = [
    "CodingArchPrivateDataDeletionEventV1",
    "CodingArchPrivateDataDeletionJournal",
]
