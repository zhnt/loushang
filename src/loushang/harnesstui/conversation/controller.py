"""Product-neutral session action coordination for conversation hosts."""

from __future__ import annotations

import asyncio
import inspect
import traceback
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol, cast

from loushang.harness.commands import CommandEffectKind
from loushang.harness.conversation import CommandExecutionRecord
from loushang.harness.host.types import HostActionResult
from loushang.harness.session import (
    SessionOperationResolver,
    SessionOperationUnavailableError,
    SessionPromptRequest,
    command_execution_record_from_result,
)
from loushang.harness.session.operations import _bind_session_operations
from loushang.harnesstui.commands.catalog import (
    ConversationCommandCatalog,
    SessionCommandsProvider,
)
from loushang.harnesstui.conversation.intents import (
    AbortIntent,
    BashIntent,
    FollowUpIntent,
    PromptIntent,
    QuitIntent,
    matches_workspace_command,
)
from loushang.harnesstui.conversation.session_reload import (
    SessionReload,
    matches_session_reload,
)

ImageParts = tuple[object, ...] | list[object] | None
SessionCommandDispatcher = Callable[
    [object], Awaitable[HostActionResult | None]
]
BashExecutor = Callable[[str, bool], Awaitable[None]]
CommandAbort = Callable[[], None | Awaitable[None]]
_LocalCommandDispatcher = Callable[[str, bool], Awaitable[HostActionResult | None]]
_LocalSessionCommand = Callable[[object, str], Awaitable[HostActionResult]]


class _WorkspaceCommandBinder(Protocol):
    def __call__(self, *, current_session: Callable[[], object]) -> _LocalCommandDispatcher: ...


class SessionConversationControllerFactory(Protocol):
    def __call__(
        self, *, session: object, runtime: object | None, verbose: bool,
        plugin_workspace: str, on_bash_record: Callable[[CommandExecutionRecord], None],
    ) -> ConversationUiController: ...


async def dispatch_current_session_command(
    get_session: Callable[[], object],
    execute: Callable[[object, str], Awaitable[HostActionResult]],
    text: str,
    *,
    has_attachments: bool,
    attachment_error: str,
    stale_result_error: str,
) -> HostActionResult:
    """Bind a local command and its result to the original active Session."""
    if has_attachments:
        return HostActionResult(error_message=attachment_error)
    session = get_session()
    result = await execute(session, text)
    if get_session() is not session:
        return HostActionResult(error_message=stale_result_error)
    return result


def bind_local_session_command_dispatch(
    get_session: Callable[[], object],
    *,
    read_session_command: Callable[[str], _LocalSessionCommand | None],
    attachment_error: str,
    stale_result_error: str,
    workspace_command: str,
    dispatch_workspace: _LocalCommandDispatcher,
) -> _LocalCommandDispatcher:
    """Route local commands before falling back to the ordinary Session input."""

    async def dispatch(text: str, has_attachments: bool) -> HostActionResult | None:
        command = read_session_command(text)
        if command is not None:
            return await dispatch_current_session_command(
                get_session, command, text, has_attachments=has_attachments,
                attachment_error=attachment_error, stale_result_error=stale_result_error,
            )
        if matches_workspace_command(text, workspace_command):
            if not text.isprintable() or text.split(maxsplit=1)[0] != workspace_command:
                return HostActionResult(error_message="Invalid local command separators.")
            try:
                result = await dispatch_workspace(text.strip(), has_attachments)
                if result is not None:
                    return result
            except Exception:
                pass
            return HostActionResult(error_message="Local workspace command unavailable.")
        return None

    return dispatch


def bind_session_command_actions(
    get_session: Callable[[], object],
    *,
    dispatch_local: _LocalCommandDispatcher,
    cancel_local: Callable[[object], Awaitable[None]],
) -> tuple[SessionCommandDispatcher, CommandAbort]:
    """Give local commands priority and keep command cleanup on the captured Session."""

    async def dispatch(intent: object) -> HostActionResult | None:
        text = getattr(intent, "text", None)
        has_attachments = bool(getattr(intent, "images", None))
        if isinstance(text, str):
            result = await dispatch_local(text, has_attachments)
            if result is not None:
                return result
        if has_attachments:
            return None
        session = get_session()
        list_commands = getattr(session, "list_commands", None)
        execute = getattr(session, "execute_command_async", None)
        if not callable(list_commands) or not callable(execute):
            return None
        return await dispatch_catalog_session_command(
            intent, session_commands=list_commands, execute=execute,
        )

    async def abort() -> None:
        session = get_session()
        try:
            await cancel_local(session)
        finally:
            command_execution = getattr(session, "command_execution", None)
            abort_command = getattr(command_execution, "abort", None)
            if not callable(abort_command):
                abort_command = getattr(session, "abort_bash", None)
            if callable(abort_command):
                abort_command()

    return dispatch, abort


def bind_user_bash_executor(
    get_session: Callable[[], object],
    *,
    on_record: Callable[[CommandExecutionRecord], None] | None = None,
) -> BashExecutor:
    """Reuse a Session's shell execution and present its recorded result."""

    async def execute(command: str, exclude_from_context: bool) -> None:
        result = await _maybe_await(
            getattr(get_session(), "execute_bash")(
                command, exclude_from_context=exclude_from_context
            )
        )
        if on_record is not None and isinstance(result, Mapping):
            on_record(
                command_execution_record_from_result(
                    command, result, exclude_from_context=exclude_from_context
                )
            )

    return execute


async def dispatch_catalog_session_command(
    intent: object,
    *,
    session_commands: SessionCommandsProvider,
    execute: Callable[[str, str], object],
) -> HostActionResult | None:
    """Resolve and display a standard Session command using explicit host ports."""
    effect = ConversationCommandCatalog(session_commands=session_commands).effect_for_route(
        "dispatch", intent
    )
    if effect is None or effect.kind is not CommandEffectKind.SESSION:
        return None
    if effect.command.source not in {"builtin", "extension"}:
        return None
    invocation_name = effect.payload.get("invocation_name")
    args = effect.payload.get("args", "")
    if not isinstance(invocation_name, str) or not isinstance(args, str):
        return None
    execution = await _maybe_await(execute(invocation_name, args))
    result = getattr(execution, "result", None)
    if result is None and not hasattr(execution, "result"):
        result = execution
    if isinstance(result, dict):
        display = result.get("display")
        if isinstance(display, str) and display:
            return HostActionResult(status_message=display)
        message = result.get("message")
        if isinstance(message, str) and message:
            if result.get("status") == "error":
                return HostActionResult(error_message=message)
            return HostActionResult(status_message=message)
    return HostActionResult(status_message=f"Command /{invocation_name} completed.")


class _TextIntent(Protocol):
    @property
    def text(self) -> str: ...


@dataclass
class ConversationUiController:
    """Coordinate conversation actions against explicit, current-session ports.

    The controller owns action sequencing and failure conversion only. Product
    composition resolves the current Session and supplies command/Bash ports;
    Harnesstui never discovers concrete Session methods.
    """

    get_operations: SessionOperationResolver
    dispatch_session_command: SessionCommandDispatcher | None = None
    execute_bash: BashExecutor | None = None
    abort_command: CommandAbort | None = None
    verbose: bool = False
    prompt_intent_type: type[object] | None = None
    bash_intent_type: type[object] | None = None
    follow_up_intent_type: type[object] | None = None
    abort_intent_type: type[object] | None = None
    quit_intent_type: type[object] | None = None
    problem_code_prefix: str = "conversation_ui"
    problem_logger: Any | None = None
    workspace_command: str | None = None
    session_reload: SessionReload | None = None

    async def dispatch(self, intent: object | None) -> HostActionResult:
        if intent is None:
            return HostActionResult(handled=False)
        try:
            if self.prompt_intent_type is not None and isinstance(
                intent, self.prompt_intent_type
            ):
                prompt_intent = cast(_TextIntent, intent)
                if self.session_reload is not None and matches_session_reload(prompt_intent.text):
                    return await self.session_reload.submit(
                        prompt_intent.text, attached=bool(getattr(intent, "images", None)),
                    )
                command_result = (
                    await self.dispatch_session_command(intent)
                    if self.dispatch_session_command is not None
                    else None
                )
                if command_result is not None:
                    return command_result
                await self.get_operations().prompt(
                    SessionPromptRequest(
                        text=prompt_intent.text,
                        images=cast(
                            tuple,
                            tuple(getattr(prompt_intent, "images", None) or ()),
                        ),
                        source="interactive",
                    )
                )
                return HostActionResult()
            if self.bash_intent_type is not None and isinstance(
                intent, self.bash_intent_type
            ):
                if self.execute_bash is None:
                    raise RuntimeError("Session does not support bash execution")
                bash_intent = cast(BashIntent, intent)
                await self.execute_bash(
                    bash_intent.command,
                    bash_intent.exclude_from_context,
                )
                return HostActionResult()
            if self.follow_up_intent_type is not None and isinstance(
                intent, self.follow_up_intent_type
            ):
                return await self.follow_up(cast(_TextIntent, intent).text)
            if self.abort_intent_type is not None and isinstance(
                intent, self.abort_intent_type
            ):
                await self.stop_active_interaction()
                return HostActionResult()
            if self.quit_intent_type is not None and isinstance(
                intent, self.quit_intent_type
            ):
                return HostActionResult(exit_code=0)
        except asyncio.CancelledError as error:
            self._record_problem(
                f"{self.problem_code_prefix}_request_cancelled",
                message="Request cancelled.",
                exc=error,
                intent=type(intent).__name__,
            )
            return HostActionResult(
                error_message="Request cancelled.",
                traceback_text=traceback.format_exc() if self.verbose else None,
            )
        except Exception as error:
            self._record_problem(
                f"{self.problem_code_prefix}_dispatch_failed",
                intent=type(intent).__name__,
                message=str(error) or error.__class__.__name__,
                exc=error,
            )
            return HostActionResult(
                error_message=str(error) or error.__class__.__name__,
                traceback_text=traceback.format_exc() if self.verbose else None,
            )
        return HostActionResult(handled=False)

    async def steer(
        self,
        text: str,
        images: ImageParts = None,
    ) -> HostActionResult:
        return await self._dispatch_text_action(
            "steer",
            text,
            images=images,
            unavailable="Steering is unavailable for this session.",
            failure_code="conversation_ui_steer_failed",
        )

    async def follow_up(
        self,
        text: str,
        images: ImageParts = None,
    ) -> HostActionResult:
        return await self._dispatch_text_action(
            "follow_up",
            text,
            images=images,
            unavailable="Follow-up is unavailable for this session.",
            failure_code="conversation_ui_follow_up_failed",
        )

    async def wait_for_idle(self) -> None:
        await self.get_operations().wait_for_idle()

    async def _dispatch_text_action(
        self,
        action: str,
        text: str,
        *,
        images: ImageParts,
        unavailable: str,
        failure_code: str,
    ) -> HostActionResult:
        if matches_workspace_command(text, self.workspace_command) or (
            self.session_reload is not None and matches_session_reload(text)
        ):
            return HostActionResult(error_message="Submit local commands when the Session is idle.")
        try:
            operations = self.get_operations()
            normalized_images = cast(tuple, tuple(images or ()))
            if action == "steer":
                operations.steer(text, images=normalized_images)
            else:
                operations.follow_up(text, images=normalized_images)
            return HostActionResult()
        except SessionOperationUnavailableError as error:
            self._record_problem(
                f"{self.problem_code_prefix}_{failure_code.removeprefix('conversation_ui_')}",
                message=str(error),
                exc=error,
            )
            return HostActionResult(error_message=unavailable)
        except Exception as error:
            self._record_problem(
                f"{self.problem_code_prefix}_{failure_code.removeprefix('conversation_ui_')}",
                message=str(error) or error.__class__.__name__,
                exc=error,
            )
            return HostActionResult(
                error_message=str(error) or error.__class__.__name__,
                traceback_text=traceback.format_exc() if self.verbose else None,
            )

    async def stop_active_interaction(self) -> None:
        """Preserve TUI Esc: abort turn, clear queues, then abort command."""

        operations = self.get_operations()
        try:
            operations.abort_turn()
        finally:
            try:
                operations.clear_queue()
            finally:
                if self.abort_command is not None:
                    await _maybe_await(self.abort_command())

    def _record_problem(self, code: str, **details: object) -> None:
        if self.problem_logger is None:
            return
        self.problem_logger.problem(
            code,
            source="agent",
            message=str(details.pop("message", "Request failed.")),
            recoverable=True,
            exc=details.pop("exc", None),
            **details,
        )


def build_standard_conversation_ui_controller(
    *,
    get_operations: SessionOperationResolver,
    dispatch_session_command: SessionCommandDispatcher | None = None,
    execute_bash: BashExecutor | None = None,
    abort_command: CommandAbort | None = None,
    verbose: bool = False,
    problem_code_prefix: str = "conversation_ui",
    problem_logger: Any | None = None,
    workspace_command: str | None = None,
    session_reload: SessionReload | None = None,
) -> ConversationUiController:
    """Bind the standard conversation intents to the shared controller."""

    return ConversationUiController(
        get_operations=get_operations,
        dispatch_session_command=dispatch_session_command,
        execute_bash=execute_bash,
        abort_command=abort_command,
        verbose=verbose,
        prompt_intent_type=PromptIntent,
        bash_intent_type=BashIntent,
        follow_up_intent_type=FollowUpIntent,
        abort_intent_type=AbortIntent,
        quit_intent_type=QuitIntent,
        problem_code_prefix=problem_code_prefix,
        problem_logger=problem_logger,
        workspace_command=workspace_command,
        session_reload=session_reload,
    )


def _build_session_conversation_ui_controller(
    *,
    session: object,
    runtime: object | None,
    read_session_command: Callable[[str], _LocalSessionCommand | None],
    attachment_error: str,
    stale_result_error: str,
    workspace_command: str,
    bind_workspace: _WorkspaceCommandBinder,
    cancel_local: Callable[[object], Awaitable[None]],
    on_bash_record: Callable[[CommandExecutionRecord], None] | None,
    verbose: bool,
    problem_code_prefix: str,
    problem_logger: Any,
    allow_session_reload: bool = False,
    restart_plain: Callable[[object], None] | None = None,
) -> ConversationUiController:
    """Attach Session command, shell and cancellation actions together."""
    current, operations = _bind_session_operations(session=session, runtime=runtime)
    dispatch_local = bind_local_session_command_dispatch(
        current,
        read_session_command=read_session_command,
        attachment_error=attachment_error,
        stale_result_error=stale_result_error,
        workspace_command=workspace_command,
        dispatch_workspace=bind_workspace(current_session=current),
    )
    dispatch, abort = bind_session_command_actions(
        current, dispatch_local=dispatch_local, cancel_local=cancel_local,
    )
    return build_standard_conversation_ui_controller(
        get_operations=operations,
        dispatch_session_command=dispatch,
        execute_bash=bind_user_bash_executor(current, on_record=on_bash_record),
        abort_command=abort,
        verbose=verbose,
        problem_code_prefix=problem_code_prefix,
        problem_logger=problem_logger,
        workspace_command=workspace_command,
        session_reload=SessionReload(
            current, getattr(runtime, "reload_current_session", None), restart_plain,
        ) if allow_session_reload else None,
    )


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


__all__ = [
    "BashExecutor",
    "CommandAbort",
    "ConversationUiController",
    "ImageParts",
    "SessionCommandDispatcher",
    "bind_session_command_actions",
    "bind_user_bash_executor",
    "build_standard_conversation_ui_controller",
    "dispatch_catalog_session_command",
    "dispatch_current_session_command",
]
