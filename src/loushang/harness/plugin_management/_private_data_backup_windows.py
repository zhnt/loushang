"""Compatibility exports for private_data.backup_windows."""

from .private_data import backup_windows as _owner
from .private_data.archive import R as R
from .private_data.archive import S as S
from .private_data.backup_windows import _ArchiveT as _ArchiveT
from .private_data.backup_windows import _BindingT as _BindingT

Callable = _owner.Callable
Path = _owner.Path
PrivateArchiveCodec = _owner.PrivateArchiveCodec
PrivateWindowsTreeIO = _owner.PrivateWindowsTreeIO
WindowsPrivateArchiveIO = _owner.WindowsPrivateArchiveIO
WindowsPrivateArchiveSnapshot = _owner.WindowsPrivateArchiveSnapshot
