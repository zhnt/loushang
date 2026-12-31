"""Compatibility exports for worker.windows.opt_in_base."""

from .worker.windows.opt_in_base import (
    CodingWindowsWorkerHistorySemanticReadV1 as CodingWindowsWorkerHistorySemanticReadV1,
)
from .worker.windows.opt_in_base import (
    CodingWindowsWorkerOptInReplayV1 as CodingWindowsWorkerOptInReplayV1,
)
from .worker.windows.opt_in_base import (
    CodingWindowsWorkerOptInSemanticBaseV1 as CodingWindowsWorkerOptInSemanticBaseV1,
)
from .worker.windows.opt_in_base import _seen as _seen

__all__ = [
    "CodingWindowsWorkerOptInReplayV1",
    "CodingWindowsWorkerOptInSemanticBaseV1",
]
