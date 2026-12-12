"""Platform-neutral failure contract for explicit ordinary Worker selection."""

from __future__ import annotations

from loushang.harness.worker.contracts import WorkerOperationError


class CodingWorkerOrdinaryBootstrapError(WorkerOperationError):
    pass


__all__ = ["CodingWorkerOrdinaryBootstrapError"]
