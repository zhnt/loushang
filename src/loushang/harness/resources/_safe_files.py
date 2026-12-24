"""Compatibility exports for existing callers."""

from loushang.plugin.offline.capture import (
    CapturedRegularFile,
    ContainedFileCaptureError,
    capture_contained_regular_file,
)
from loushang.plugin.offline.capture import (
    ResourceReadBudgetExceeded as ResourceReadBudgetExceeded,
)
from loushang.plugin.offline.capture import (
    capture_contained_directory_identity as capture_contained_directory_identity,
)

__all__ = [
    "CapturedRegularFile",
    "ContainedFileCaptureError",
    "capture_contained_regular_file",
]
