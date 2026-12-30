"""Load the exact query implementations when the product binds each route."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.harness.session._worker_operator_query import (
        SelectedWorkerOperatorQuery,
    )
    from loushang.harness.session.agent_product import WorkerSymbolQueryToolExecution


def load_query_tool() -> type[WorkerSymbolQueryToolExecution]:
    from loushang.harness.session.agent_product import WorkerSymbolQueryToolExecution

    return WorkerSymbolQueryToolExecution


def load_operator_query() -> type[SelectedWorkerOperatorQuery]:
    from loushang.harness.session._worker_operator_query import (
        SelectedWorkerOperatorQuery,
    )

    return SelectedWorkerOperatorQuery
