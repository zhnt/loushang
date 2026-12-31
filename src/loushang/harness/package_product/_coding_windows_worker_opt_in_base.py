"""Compatibility exports for worker.windows.opt_in_base."""

from .worker.windows import opt_in_base as _impl
from .worker.windows.opt_in_base import __all__ as __all__

CodingWindowsWorkerHistorySemanticReadV1 = _impl.CodingWindowsWorkerHistorySemanticReadV1
CodingWindowsWorkerOptInReplayV1 = _impl.CodingWindowsWorkerOptInReplayV1
CodingWindowsWorkerOptInSemanticBaseV1 = _impl.CodingWindowsWorkerOptInSemanticBaseV1
_seen = _impl._seen
