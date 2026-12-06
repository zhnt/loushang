"""Bind the native Coding Resume authority to the shared history screen."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import TextIO

from loushang.coding.resume.history import (
    CodingResumeHistoryPreview,
    CodingResumeRecentPage,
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
from loushang.harness.session._coding_resume_model_outcome import (
    observe_coding_resume_model_outcome,
)
from loushang.harness.session.facade import SessionApprovalInteractionPort
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
)
from loushang.harnesstui.conversation.agent_application import (
    ResumeHistoryActions,
    prepare_resume_history_screen,
)
from loushang.harnesstui.conversation.application_host import (
    PreparedScreenConversationRun,
    PreparedScreenSurfacePort,
)
from loushang.harnesstui.conversation.control import ConversationTextAction
from loushang.harnesstui.conversation.run_context import RebindableEventSource

PrepareHistoryInput = Callable[
    [ConversationTextAction, Callable[[CodingResumeInputLookupQueryV1], None]],
    Awaitable[CodingRuntimePreparedResume],
]


class _HistoryActions(
    ResumeHistoryActions[
        CodingRuntimePreparedResume, CodingResumeHistoryPreview, CodingResumeInputLookupQueryV1,
    ]
):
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
        super().__init__(
            runtime=runtime,
            target=target,
            history=history if isinstance(history, CodingResumeHistoryPreview) else None,
            recent_records=history.records,
            app=app,
            prepare_input=prepare_input,
            query_type=CodingResumeInputLookupQueryV1,
            observe_outcome=observe_coding_resume_model_outcome,
            stderr=stderr,
            events=events,
        )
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
