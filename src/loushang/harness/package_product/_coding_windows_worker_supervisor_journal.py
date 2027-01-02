"""Compatibility exports for worker.windows.supervisor_journal."""

from .worker.windows import supervisor_journal as _impl
from .worker.windows.supervisor_journal import __all__ as __all__
from .worker.windows.supervisor_journal import (
    open_coding_windows_product_worker_supervisor_journal as open_coding_windows_product_worker_supervisor_journal,
)

CodingWindowsProductWorkerSupervisorJournal = _impl.CodingWindowsProductWorkerSupervisorJournal
_seen = _impl._seen
