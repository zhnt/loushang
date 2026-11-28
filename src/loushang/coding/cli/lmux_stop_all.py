"""Compatibility import for the managed-mux stop batch."""

from loushang.apphost.integrations._managed_mux_command import (
    _ManagedMuxStopBatch as StopAll,
)

__all__ = ["StopAll"]
