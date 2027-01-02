"""Compatibility exports for worker.windows.history_preparation."""

from .worker.windows import history_preparation as _impl
from .worker.windows.history_preparation import __all__ as __all__

CodingWindowsWorkerHistoryPreparationV1 = _impl.CodingWindowsWorkerHistoryPreparationV1
_receipt_io = _impl._receipt_io
