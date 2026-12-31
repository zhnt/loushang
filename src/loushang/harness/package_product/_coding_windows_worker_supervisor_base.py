"""Compatibility exports for worker.windows.supervisor_base."""

from .worker.windows import supervisor_base as _impl
from .worker.windows.supervisor_base import __all__ as __all__

CodingWindowsWorkerHistorySemanticReadV1 = _impl.CodingWindowsWorkerHistorySemanticReadV1
CodingWindowsWorkerSupervisorReplayV1 = _impl.CodingWindowsWorkerSupervisorReplayV1
CodingWindowsWorkerSupervisorSemanticBaseV1 = _impl.CodingWindowsWorkerSupervisorSemanticBaseV1
_seen = _impl._seen
