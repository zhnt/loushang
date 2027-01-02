"""Compatibility exports for worker.windows.launch_intent."""

from .worker.windows import launch_intent as _impl
from .worker.windows.launch_intent import __all__ as __all__

CodingWindowsWorkerLaunchIntentError = _impl.CodingWindowsWorkerLaunchIntentError
CodingWindowsWorkerLaunchIntentV1 = _impl.CodingWindowsWorkerLaunchIntentV1
_INTENT_RECORDS = _impl._INTENT_RECORDS
_MAX_BYTES = _impl._MAX_BYTES
_seen = _impl._seen
