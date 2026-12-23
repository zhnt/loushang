"""Staged Worker query Tool registration and symbol consumer binding."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.harness.runtime.registration import RegistrationOwner

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import (
        AgentProductSession,
        _WorkerOrdinarySessionBindingMethods,
        _WorkerQueryTool,
        _WorkerSymbolQuery,
    )


class SessionWorkerQuery:
    """Stage the selected Worker query Tool and bind its Session consumer."""

    def __init__(self, session: AgentProductSession) -> None:
        self._session = session

    def stage_worker_query_tool(
        self,
        tool: _WorkerQueryTool | None,
        worker: _WorkerOrdinarySessionBindingMethods | None,
        *,
        product_id: str,
    ) -> None:
        """Hold the selected generation until the Session publishes or retires it."""
        if tool is None:
            return
        assert worker is not None
        receipt = worker.activation_receipt
        assert receipt is not None
        self._session._worker_turn_tool_lease = self._session._composition.tool_controller.stage_runtime_tool(
            tool.definition(),
            owner=RegistrationOwner(
                owner_kind="product",
                owner_id=product_id,
                runtime_id=f"{self._session.session_manager.get_header().conversation_id}:{tool.plugin_id}:query",
                generation=receipt.policy.owner_selection_generation,
            ),
        )

    async def query_worker_symbol(self, symbol: str) -> str:
        """Query the selected Worker through the prepared Session graph."""
        await self._session.prepare_model_call_runtime()
        return await self.bind_worker_symbol_consumer().query(symbol=symbol)

    def bind_worker_symbol_consumer(self) -> _WorkerSymbolQuery:
        from loushang.harness.session.agent_product import (
            capture_worker_symbol_consumer,
        )

        load = self._session._load_worker_preparation
        if load is None:
            raise NotImplementedError(
                "Session does not provide a Worker query consumer"
            )
        return capture_worker_symbol_consumer(self._session, load().query_consumer_type)
