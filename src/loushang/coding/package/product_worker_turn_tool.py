"""One explicitly selected Coding turn Tool over the Product Worker query facet."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.package.worker_tool_identity import CODING_WORKER_QUERY_TOOL_NAME
from loushang.harness.session.agent_product import (
    WorkerSymbolQueryToolExecution,
    _WorkerQuerySession,
)

from .product_worker_query_consumer import _CODING_WORKER_QUERY_PROFILE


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

    _query_profile = _CODING_WORKER_QUERY_PROFILE

__all__ = ["CODING_WORKER_QUERY_TOOL_NAME", "CodingWorkerTurnToolBinding"]
