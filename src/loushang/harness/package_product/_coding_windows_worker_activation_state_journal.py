"""Compatibility exports for worker.windows.activation_state_journal."""

from .worker.windows import activation_state_journal as _impl
from .worker.windows.activation_state_journal import __all__ as __all__
from .worker.windows.activation_state_journal import (
    open_coding_windows_product_worker_activation_state_store as open_coding_windows_product_worker_activation_state_store,
)

CodingWindowsWorkerActivationStateJournal = _impl.CodingWindowsWorkerActivationStateJournal
CodingWindowsWorkerActivationStateStore = _impl.CodingWindowsWorkerActivationStateStore
_head_bytes = _impl._head_bytes
_seen = _impl._seen
