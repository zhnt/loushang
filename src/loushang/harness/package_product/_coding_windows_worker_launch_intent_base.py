"""Compatibility exports for worker.windows.launch_intent_base."""

from .worker.windows import launch_intent_base as _impl
from .worker.windows.launch_intent_base import __all__ as __all__

CodingWindowsWorkerHistorySemanticReadV1 = _impl.CodingWindowsWorkerHistorySemanticReadV1
CodingWindowsWorkerLaunchIntentReplayV1 = _impl.CodingWindowsWorkerLaunchIntentReplayV1
CodingWindowsWorkerLaunchIntentSemanticBaseV1 = _impl.CodingWindowsWorkerLaunchIntentSemanticBaseV1
_seen = _impl._seen
