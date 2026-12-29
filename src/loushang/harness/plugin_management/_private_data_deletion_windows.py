"""Compatibility exports for private_data.deletion_windows."""

from .private_data import deletion_windows as _owner
from .private_data.deletion_windows import _EventT as _EventT
from .private_data.deletion_windows import _TargetT as _TargetT

Callable = _owner.Callable
ClassVar = _owner.ClassVar
Path = _owner.Path
PrivateWindowsTreeIO = _owner.PrivateWindowsTreeIO
TYPE_CHECKING = _owner.TYPE_CHECKING
WindowsDeletionDomain = _owner.WindowsDeletionDomain
WindowsInstallationRootGeneration = _owner.WindowsInstallationRootGeneration
WindowsPrivateDeletionTransaction = _owner.WindowsPrivateDeletionTransaction
decode_windows_deletion_event = _owner.decode_windows_deletion_event
require_finished_windows_deletion = _owner.require_finished_windows_deletion
require_windows_private_data_removal = _owner.require_windows_private_data_removal
validate_windows_deletion_sequence = _owner.validate_windows_deletion_sequence
_WindowsDeletionConfirmations = _owner._WindowsDeletionConfirmations
_WindowsInstallationRootLineage = _owner._WindowsInstallationRootLineage
