from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.harness.session import SessionOperationResolver
    from loushang.harnesstui.conversation.input_policy import ConversationCapabilities

from loushang.foundation.observability import get_log, log_context
from loushang.foundation.runtime_scope import RuntimeScope, RuntimeSweepReport
from loushang.harnesstui.conversation.host import (
    ConversationScreenRunProfile,
    ConversationScreenRuntimeProfile,
)
from loushang.harnesstui.conversation.input import (
    ClipboardImageInputRouterBuilder,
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


def project_coding_capabilities(
    binding_key: tuple[str, ...], resolver: SessionOperationResolver, *, clipboard_declared: bool,
) -> ConversationCapabilities:
    """Read declarations only; never resolve operations or pending approvals."""
    from loushang.harnesstui.conversation.agent_application import (
        project_agent_screen_capabilities,
    )

    return project_agent_screen_capabilities(
        binding_key, resolver, clipboard_declared=clipboard_declared,
        product_commands_declared=True,
    )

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


def build_runtime_screen_input_router(
    scope: RuntimeScope,
) -> ClipboardImageInputRouterBuilder:
    """Bind the application-owned runtime scope into the standard router."""

    return bind_clipboard_image_input_router(
        policy=_SCREEN_INPUT_POLICY, runtime_scope=scope,
    )


def _observe_runtime_sweep(report: RuntimeSweepReport) -> None:
    log.debug_event(
        "runtime",
        "sweep",
        inspected=report.inspected,
        active=report.active,
        removed=report.removed,
        removed_bytes=report.removed_bytes,
        skipped=report.skipped,
        failed=report.failed,
    )


def _runtime_observability_context(scope: RuntimeScope):
    return log_context(run_id=scope.run_id)


CODING_SCREEN_RUN_PROFILE = ConversationScreenRunProfile(
    input_router_factory=build_screen_input_router,
    interruption_message=CODING_INTERRUPTION_MESSAGE,
    cancellation_message=CODING_CANCELLATION_MESSAGE,
    runtime=ConversationScreenRuntimeProfile(
        input_router_factory=build_runtime_screen_input_router,
        observe_sweep=_observe_runtime_sweep,
        context_factory=_runtime_observability_context,
    ),
)

__all__ = [
    "CODING_CANCELLATION_MESSAGE",
    "CODING_CONVERSATION_INPUT_POLICY",
    "CODING_INTERRUPTION_MESSAGE",
    "CODING_SCREEN_RUN_PROFILE",
    "build_runtime_screen_input_router",
    "build_screen_input_router",
]
