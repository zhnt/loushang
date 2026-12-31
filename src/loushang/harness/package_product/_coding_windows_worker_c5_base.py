"""Compatibility exports for worker.windows.c5_base."""

from .worker.windows import c5_base as _impl
from .worker.windows.c5_base import __all__ as __all__

CodingWindowsWorkerC5ReplayV1 = _impl.CodingWindowsWorkerC5ReplayV1
CodingWindowsWorkerC5SemanticBaseV1 = _impl.CodingWindowsWorkerC5SemanticBaseV1
CodingWindowsWorkerHistorySemanticReadV1 = _impl.CodingWindowsWorkerHistorySemanticReadV1
_seen = _impl._seen
