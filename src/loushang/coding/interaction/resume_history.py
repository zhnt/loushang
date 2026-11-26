"""Bind the native Coding Resume authority to the shared history screen."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import TextIO

from loushang.coding.resume.activation_attempt import CodingResumeRecoveryRequired
from loushang.coding.resume.history import (
    CodingResumeHistoryPreview,
    CodingResumeRecentPage,
)
from loushang.coding.resume.input_lookup import CodingResumeInputLookupQueryV1
from loushang.coding.resume.model_outcome import (
    CodingResumeModelOutcomeObservationV1,
    observe_coding_resume_model_outcome,
)
from loushang.coding.runtime.agent_session_runtime import (
    AgentSessionRuntime,
    CodingRuntimePreparedResume,
)
from loushang.coding.ui.product_binding import (
    build_coding_ui_controller,
    build_screen_coding_action_host,
)
from loushang.coding.ui.screen_app import ScreenCodingTuiApp
from loushang.coding.ui.screen_input import CODING_SCREEN_RUN_PROFILE
from loushang.harness.session.facade import SessionApprovalInteractionPort
from loushang.harnesstui.conversation.agent_application import (
    RESUME_RECOVERY_REQUIRED,
    ResumeHistoryActions,
    prepare_resume_history_screen,
    resume_recovery_message,
)
from loushang.harnesstui.conversation.agent_binding import (
    agent_session_history_records,
)
from loushang.harnesstui.conversation.application_host import (
    PreparedScreenConversationRun,
    PreparedScreenSurfacePort,
)
from loushang.harnesstui.conversation.control import ConversationTextAction
from loushang.harnesstui.conversation.run_context import RebindableEventSource
from loushang.tui.transcript import DisplayRecord

PrepareHistoryInput = Callable[
    [ConversationTextAction, Callable[[CodingResumeInputLookupQueryV1], None]],
    Awaitable[CodingRuntimePreparedResume],
]


class _HistoryActions(ResumeHistoryActions[CodingRuntimePreparedResume]):
    _runtime: AgentSessionRuntime

    def __init__(
        self,
        *,
        runtime: AgentSessionRuntime,
        target: Path,
        history: CodingResumeHistoryPreview | CodingResumeRecentPage,
        app: ScreenCodingTuiApp,
        prepare_input: PrepareHistoryInput | None,
        stderr: TextIO,
        events: RebindableEventSource,
    ) -> None:
        self._target = target
        self._history = history
        self._prepare_input = prepare_input
        source_records = (
            history.selected_records
            if isinstance(history, CodingResumeHistoryPreview)
            else history.records
        )
        super().__init__(
            runtime=runtime,
            app=app,
            records=agent_session_history_records(source_records),
            stderr=stderr,
            events=events,
        )
        self._query: CodingResumeInputLookupQueryV1 | None = None
        self._recovery: CodingResumeModelOutcomeObservationV1 | None = None
        self._live = build_screen_coding_action_host(
            presenter=app,
            controller=build_coding_ui_controller(
                session=None,
                runtime=runtime,
                plugin_workspace=app.state.cwd,
                on_bash_record=app.append_command_execution_record,
            ),
            stderr=stderr,
            verbose=False,
        )

    def _observe_input(self, query: CodingResumeInputLookupQueryV1) -> None:
        if type(query) is not CodingResumeInputLookupQueryV1 or self._query is not None:
            raise ValueError("Resume input identity observation differs from the first input")
        self._query = query  # Lookup data only, including uncertain commits.

    async def _observe_recovery(self) -> str:
        """Refresh exact persisted history through the original Root read entry.

        Observation grants no retry or execution. Missing input stays unknown;
        only the Transcript owner with a staged record can prove absence.
        """

        self._recovery = None
        if self._query is None:
            return RESUME_RECOVERY_REQUIRED
        try:
            history = await self._runtime.preview_resume_history(self._target)
            if not isinstance(self._history, CodingResumeHistoryPreview):
                raise ValueError("Resume recovery history target changed")
            prefix = self._history.selected_records
            if (
                history.header_preview.header != self._history.header_preview.header
                or history.selected_records[:len(prefix)] != prefix
            ):
                raise ValueError("Resume recovery history target changed")
            self._recovery = observe_coding_resume_model_outcome(history, self._query)
            if self._recovery.input_record_id is not None:
                self._records = agent_session_history_records(history.selected_records)
        except Exception:
            return "Unable to verify the saved input. Recovery is required before another input."
        return resume_recovery_message(
            self._recovery.status, saved_input=self._recovery.input_record_id is not None,
        )

    def _can_prepare_input(self) -> bool:
        if not isinstance(self._history, CodingResumeHistoryPreview):
            self._error(
                "Writable continuation is unavailable until the selected "
                "history can be fully verified."
            )
            return False
        if self._prepare_input is None:
            raise RuntimeError("Verified Resume history has no input preparer")
        return True

    async def _prepare_history_input(
        self, action: ConversationTextAction, current_view: Callable[[], None]
    ) -> CodingRuntimePreparedResume:
        history = self._history
        prepare_input = self._prepare_input
        assert (
            isinstance(history, CodingResumeHistoryPreview)
            and prepare_input is not None
        )
        with self._runtime.resume_history_view_scope(
            self._target,
            history,
            require_current_view=current_view,
        ):
            return await prepare_input(action, self._observe_input)

    def _committed_history_records(
        self, prepared: CodingRuntimePreparedResume
    ) -> tuple[DisplayRecord, ...]:
        history = self._history
        assert isinstance(history, CodingResumeHistoryPreview)
        continuation = prepared.continuation
        manager = continuation.session._coding_session_manager
        with manager._lifecycle_session.sync_operation_scope():
            attempt, _ = manager._require_committed_resume_input(
                continuation.attempt_id,
                continuation.input_record_id,
            )
            if (
                manager.session_file != self._target
                or attempt.session_id != history.header_preview.header.conversation_id
                or attempt.original_leaf_id != history.selected_leaf_id
                or attempt.ancestry_digest != history.selected_ancestry_digest
                or self._query != continuation.input_lookup_query
            ):
                raise CodingResumeRecoveryRequired("input.history_view_changed")
            return agent_session_history_records(manager.get_active_entries())


def build_coding_resume_history_screen(
    *,
    runtime: AgentSessionRuntime,
    session_ref: str | Path,
    history: CodingResumeHistoryPreview | CodingResumeRecentPage,
    app: ScreenCodingTuiApp,
    prepare_input: PrepareHistoryInput | None,
    surface: PreparedScreenSurfacePort,
    stderr: TextIO,
    approval_interaction: SessionApprovalInteractionPort | None = None,
) -> PreparedScreenConversationRun:
    """Prepare real history without an Agent or eager model preparation.

    The caller supplies its original current-admission/approval surface and
    Resume preparer. This entry itself issues no permission or replay grant.
    """

    if runtime.current_session is not None:
        raise ValueError("History screen requires an unselected native Root")
    target = runtime.resolve_discovered_session_source(session_ref).path
    events = RebindableEventSource(None)
    actions = _HistoryActions(
        runtime=runtime,
        target=target,
        history=history,
        app=app,
        prepare_input=prepare_input,
        stderr=stderr,
        events=events,
    )

    return prepare_resume_history_screen(
        app=app,
        actions=actions,
        surface=surface,
        events=events,
        profile=CODING_SCREEN_RUN_PROFILE,
        approval_interaction=approval_interaction,
    )
