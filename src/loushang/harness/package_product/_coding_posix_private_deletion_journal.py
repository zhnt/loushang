"""Compatibility exports for private_data.posix.deletion_journal."""

from .private_data.posix import deletion_journal as _impl
from .private_data.posix.deletion_journal import __all__ as __all__

CodingArchPrivateDataDeletionEventV1 = _impl.CodingArchPrivateDataDeletionEventV1
CodingArchPrivateDataDeletionJournal = _impl.CodingArchPrivateDataDeletionJournal
PluginPrivateDataDeletionConfirmationV1 = _impl.PluginPrivateDataDeletionConfirmationV1
PluginPrivateDataDeletionPlanV1 = _impl.PluginPrivateDataDeletionPlanV1
_tombstone_name = _impl._tombstone_name
