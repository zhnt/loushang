"""Compatibility exports for private_data.snapshot."""

from .private_data import snapshot as _impl
from .private_data.snapshot import __all__ as __all__

ClassVar = _impl.ClassVar
CodingArchPrivateDataMemberV1 = _impl.CodingArchPrivateDataMemberV1
CodingArchPrivateDataTargetSnapshotV1 = _impl.CodingArchPrivateDataTargetSnapshotV1
_MAX_ENTRIES = _impl._MAX_ENTRIES
_MAX_FILE_BYTES = _impl._MAX_FILE_BYTES
_MAX_TOTAL_BYTES = _impl._MAX_TOTAL_BYTES
_OWNER_ID = _impl._OWNER_ID
_capture_target_snapshot = _impl._capture_target_snapshot
_identity = _impl._identity
