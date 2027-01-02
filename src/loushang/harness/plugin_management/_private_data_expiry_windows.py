"""Compatibility exports for private_data.expiry_windows."""

from .private_data import expiry_windows as _owner
from .private_data.archive import R as R
from .private_data.expiry_windows import _ArchiveT as _ArchiveT
from .private_data.expiry_windows import _ConfirmationT as _ConfirmationT
from .private_data.expiry_windows import _EventT as _EventT
from .private_data.expiry_windows import _PlanT as _PlanT
from .private_data.expiry_windows import _SourceT as _SourceT

Any = _owner.Any
Callable = _owner.Callable
ClassVar = _owner.ClassVar
PrivateWindowsTreeIO = _owner.PrivateWindowsTreeIO
WindowsPrivateArchiveIO = _owner.WindowsPrivateArchiveIO
WindowsPrivateExpiryEvidence = _owner.WindowsPrivateExpiryEvidence
WindowsPrivateExpiryTransaction = _owner.WindowsPrivateExpiryTransaction
WindowsPrivateRestoreTransaction = _owner.WindowsPrivateRestoreTransaction
require_windows_expiry_recovery_authority = _owner.require_windows_expiry_recovery_authority
require_windows_expiry_restore_binding = _owner.require_windows_expiry_restore_binding
_ExpiryEvent = _owner._ExpiryEvent
_ExpiryProduct = _owner._ExpiryProduct
