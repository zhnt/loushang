"""Extension and branch-summary hooks for AgentProductSession compaction."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from typing import TYPE_CHECKING

from loushang.harness.extensions.context import SessionBeforeCompactEvent
from loushang.harness.runtime import CancellationSignal
from loushang.harness.transcript import (
    BranchSummaryOutput,
    CompactionHookDecision,
    CompactionHookRequest,
    CompactionResult,
)

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import AgentProductSession


class SessionCompactionHook:
    """Coordinate Product extension and branch-summary callbacks for compaction."""

    def __init__(self, session: AgentProductSession) -> None:
        self._session = session

    def branch_summary_runner(
        self,
        *,
        custom_instructions: str | None,
        replace_instructions: bool,
    ) -> Callable[
        [Sequence[object], CancellationSignal], Awaitable[BranchSummaryOutput]
    ]:
        session = self._session

        async def run(
            entries: Sequence[object], signal: CancellationSignal
        ) -> BranchSummaryOutput:
            session._require_resumed_model()
            return await session._execute_product_branch_summary(
                entries,
                model=session.agent.model,
                signal=signal,
                custom_instructions=custom_instructions,
                replace_instructions=replace_instructions,
                prepare_model_call=session.agent.prepare_model_call,
            )

        return run

    async def before_compaction(
        self,
        request: CompactionHookRequest,
    ) -> CompactionHookDecision | None:
        session = self._session
        extension_runner = session._extension_runner
        if extension_runner is None:
            return None
        decision = await extension_runner.before_session_compact(
            SessionBeforeCompactEvent(
                reason=request.reason,
                cwd=str(session.session_manager.get_cwd()),
                custom_instructions=request.custom_instructions,
            )
        )
        if decision is not None and decision.cancel:
            session._sync_extension_diagnostics(phase="runtime")
            return CompactionHookDecision(cancel=True)
        result = decision.compaction if decision is not None else None
        if result is not None and not isinstance(result, CompactionResult):
            raise TypeError(
                "Extension compaction hooks must return a CompactionResult."
            )
        return CompactionHookDecision(result=result) if result is not None else None

    async def after_compaction(
        self,
        result: CompactionResult,
        record_id: str,
        from_hook: bool,
    ) -> None:
        session = self._session
        extension_runner = session._extension_runner
        if extension_runner is None:
            return
        await extension_runner.emit_agent_event(
            {
                "type": "session_compact",
                "compaction": result,
                "compaction_entry": session.session_manager.get_entry(record_id),
                "from_extension": from_hook,
            },
            cwd=session.session_manager.get_cwd(),
        )
