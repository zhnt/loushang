from __future__ import annotations

from dataclasses import replace
from functools import partial

from loushang.foundation.observability import get_log
from loushang.harness.diagnostics.observability_runtime import (
    log_runtime_sweep,
    runtime_scope_log_context,
)
from loushang.harnesstui.conversation.host import (
    ConversationScreenRunProfile,
    ConversationScreenRuntimeProfile,
)
from loushang.harnesstui.conversation.input import (
    bind_clipboard_image_input_router,
)
from loushang.harnesstui.conversation.input_policy import (
    DEFAULT_CONVERSATION_INPUT_POLICY,
    LocalCommandSubmissionPolicy,
)

CODING_INTERRUPTION_MESSAGE = (
    "Conversation interrupted - tell the model what to do differently."
)
CODING_CANCELLATION_MESSAGE = "Operation aborted"

CODING_CONVERSATION_INPUT_POLICY = DEFAULT_CONVERSATION_INPUT_POLICY

log = get_log(__name__).bind(component="CodingScreenRuntime")


def _load_goal_submission_policy() -> LocalCommandSubmissionPolicy:
    from loushang.coding.interaction.goal import is_goal_command, is_goal_control

    return LocalCommandSubmissionPolicy(
        matches=is_goal_command, allowed_while_running=is_goal_control,
        attachment_error="/goal accepts text only; remove attachments first.",
        running_error="Goal execution command unavailable while running; use /goal status or cancel.",
    )


_SCREEN_INPUT_POLICY = replace(
    CODING_CONVERSATION_INPUT_POLICY, load_local_command_policy=_load_goal_submission_policy,
)

build_screen_input_router = bind_clipboard_image_input_router(
    policy=_SCREEN_INPUT_POLICY,
)


_RUNTIME_PROFILE = ConversationScreenRuntimeProfile.with_clipboard_input(
    policy=_SCREEN_INPUT_POLICY, observe_sweep=partial(log_runtime_sweep, log),
    context_factory=runtime_scope_log_context,
)
build_runtime_screen_input_router = _RUNTIME_PROFILE.input_router_factory

CODING_SCREEN_RUN_PROFILE = ConversationScreenRunProfile(
    input_router_factory=build_screen_input_router,
    interruption_message=CODING_INTERRUPTION_MESSAGE,
    cancellation_message=CODING_CANCELLATION_MESSAGE,
    runtime=_RUNTIME_PROFILE,
)

__all__ = [
    "CODING_CANCELLATION_MESSAGE",
    "CODING_CONVERSATION_INPUT_POLICY",
    "CODING_INTERRUPTION_MESSAGE",
    "CODING_SCREEN_RUN_PROFILE",
    "build_runtime_screen_input_router",
    "build_screen_input_router",
]
