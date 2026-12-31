"""Compatibility exports for private_data.snapshot."""

from .private_data.snapshot import _MAX_ENTRIES as _MAX_ENTRIES
from .private_data.snapshot import _MAX_FILE_BYTES as _MAX_FILE_BYTES
from .private_data.snapshot import _MAX_TOTAL_BYTES as _MAX_TOTAL_BYTES
from .private_data.snapshot import _OWNER_ID as _OWNER_ID
from .private_data.snapshot import ClassVar as ClassVar
from .private_data.snapshot import (
    CodingArchPrivateDataMemberV1 as CodingArchPrivateDataMemberV1,
)
from .private_data.snapshot import (
    CodingArchPrivateDataTargetSnapshotV1 as CodingArchPrivateDataTargetSnapshotV1,
)
from .private_data.snapshot import _capture_target_snapshot as _capture_target_snapshot
from .private_data.snapshot import _identity as _identity

__all__ = [
    "CodingArchPrivateDataMemberV1",
    "CodingArchPrivateDataTargetSnapshotV1",
]
