"""Compatibility exports for private_data.root_windows."""

from .private_data import root_windows as _owner
from .private_data.root_windows import G as G
from .private_data.root_windows import _CaptureResultT as _CaptureResultT
from .private_data.root_windows import _TargetT as _TargetT

Callable = _owner.Callable
Path = _owner.Path
WindowsInstallationRootGeneration = _owner.WindowsInstallationRootGeneration
WindowsPrivateReceiptIO = _owner.WindowsPrivateReceiptIO
read_windows_private_target = _owner.read_windows_private_target
require_unchanged_windows_target = _owner.require_unchanged_windows_target
_CaptureTarget = _owner._CaptureTarget
_DeletionRecords = _owner._DeletionRecords
_RootDeletionTarget = _owner._RootDeletionTarget
_WindowsInstallationRootLineage = _owner._WindowsInstallationRootLineage
