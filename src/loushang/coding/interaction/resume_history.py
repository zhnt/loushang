"""Bind the native Coding Resume authority to the shared history screen."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import TextIO

from loushang.coding.runtime.agent_session_runtime import (
    AgentSessionRuntime,
    CodingRuntimePreparedResume,
)
from loushang.coding.ui.product_binding import (
    build_coding_ui_controller,
)
from loushang.coding.ui.screen_app import ScreenCodingTuiApp
from loushang.coding.ui.screen_input import CODING_SCREEN_RUN_PROFILE
from loushang.harness.session._coding_resume_history import (
    CodingResumeHistoryPreview,
    CodingResumeRecentPage,
)
from loushang.harness.session._coding_resume_model_outcome import (
    observe_coding_resume_model_outcome,
)
from loushang.harness.session.facade import SessionApprovalInteractionPort
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
)
from loushang.harnesstui.conversation.agent_application import (
    bind_agent_screen_controller,
    prepare_resume_history_screen,
)
from loushang.harnesstui.conversation.agent_binding import (
    build_agent_screen_action_host,
)
from loushang.harnesstui.conversation.application_host import (
    PreparedScreenConversationRun,
    PreparedScreenSurfacePort,
)
from loushang.harnesstui.conversation.control import ConversationTextAction

PrepareHistoryInput = Callable[
    [ConversationTextAction, Callable[[CodingResumeInputLookupQueryV1], None]],
    Awaitable[CodingRuntimePreparedResume],
]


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

    return prepare_resume_history_screen(
        runtime=runtime,
        session_ref=session_ref,
        history=history,
        history_type=CodingResumeHistoryPreview,
        query_type=CodingResumeInputLookupQueryV1,
        observe_outcome=observe_coding_resume_model_outcome,
        app=app,
        prepare_input=prepare_input,
        surface=surface,
        stderr=stderr,
        profile=CODING_SCREEN_RUN_PROFILE,
        approval_interaction=approval_interaction,
        selected_session_error="History screen requires an unselected native Root",
        build_live=lambda: build_agent_screen_action_host(
            presenter=app,
            controller=bind_agent_screen_controller(
                app, build_controller=build_coding_ui_controller, session=None,
                runtime=runtime, cwd=app.state.cwd, verbose=False,
            ),
            stderr=stderr,
            verbose=False,
        ),
    )
