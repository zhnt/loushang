"""One explicitly selected Coding turn Tool over the Product Worker query facet."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.package.worker_tool_identity import CODING_WORKER_QUERY_TOOL_NAME
from loushang.harness.session.agent_product import (
    WorkerSymbolQueryToolExecution,
    _WorkerQuerySession,
)

from .product_worker_query_consumer import validate_coding_worker_query_symbol


@dataclass(slots=True)
class CodingWorkerTurnToolBinding(WorkerSymbolQueryToolExecution):
    """Hold a Session-owned facet Consumer without granting ambient Host access."""

    plugin_id: str
    _session: _WorkerQuerySession | None = None

    _product_label = "Coding"
    _name = CODING_WORKER_QUERY_TOOL_NAME
    _description = (
        "Query one symbol through the explicitly selected read-only "
        "Coding Worker Provider."
    )

    @staticmethod
    def _validate_symbol(symbol: str) -> str:
        return validate_coding_worker_query_symbol(symbol)

__all__ = ["CODING_WORKER_QUERY_TOOL_NAME", "CodingWorkerTurnToolBinding"]
