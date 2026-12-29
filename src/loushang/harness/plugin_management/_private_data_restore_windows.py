"""Compatibility exports for private_data.restore_windows."""

from .private_data import restore_windows as _owner
from .private_data.restore_windows import _ConfirmationT as _ConfirmationT
from .private_data.restore_windows import _EventT as _EventT
from .private_data.restore_windows import _PlanT as _PlanT
from .private_data.restore_windows import _PublicationT as _PublicationT
from .private_data.restore_windows import _SourceT as _SourceT

ClassVar = _owner.ClassVar
Field = _owner.Field
Pattern = _owner.Pattern
PrivateWindowsTreeIO = _owner.PrivateWindowsTreeIO
WindowsPrivateRestoreEvidence = _owner.WindowsPrivateRestoreEvidence
WindowsPrivateRestoreHistory = _owner.WindowsPrivateRestoreHistory
WindowsPrivateRestoreTransaction = _owner.WindowsPrivateRestoreTransaction
WindowsRestorePublication = _owner.WindowsRestorePublication
decode_windows_restore_event = _owner.decode_windows_restore_event
validate_windows_restore_sequence = _owner.validate_windows_restore_sequence
_RestorePlan = _owner._RestorePlan
_WindowsInstallationRootLineage = _owner._WindowsInstallationRootLineage
