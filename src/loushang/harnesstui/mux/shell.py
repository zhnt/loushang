"""Explicit Hosted Mux interaction owner over a borrowed AppClient."""

from __future__ import annotations

import asyncio
import shlex
from collections.abc import Awaitable, Callable, Coroutine
from functools import partial
from secrets import token_hex
from typing import Protocol, TypeVar

from loushang.appserver.client import AppServicePortV1, SessionDiscoveryPortV1
from loushang.appserver.execution.client import ExecutionPortV1
from loushang.appserver.execution.recovery import SubmissionRecoveryV1
from loushang.appserver.protocol import (
    AckV1,
    AppErrorCodeV1,
    AppServiceError,
    InteractionOutcomeV1,
    InteractionRespondV1,
    MuxMemberCloseV1,
    MuxSelectorV1,
    MuxSpaceV1,
    SessionOpenSpecV1,
    SessionScopeV1,
)
from loushang.tui import Composer
from loushang.tui.completion import SlashCommand, SlashCommandCompletionProvider
from loushang.tui.input import InputEvent
from loushang.tui.theme import ThemeResolver

from ..conversation.input import ConversationInputRouter
from ..conversation.input_policy import ConversationCapabilities, ConversationOperation
from ._session_commands import MODEL_COMMANDS, HostedSessionCommandUI, command_name
from ._shell_screen import HostedMuxScreenV1, safe_text
from ._shell_tasks import ShellActions, join, owned_task
from .controller import HostedMuxControllerV1
from .conversation_binding import (
    ConversationMode,
    ExecutionSubmissionKey,
    submit_hosted_conversation_action,
)
from .model import HarnessWindowState, HostedMuxState
from .projection import project_capabilities
from .reducer import select_next, select_previous, select_window, set_active_draft
from .session_picker import SessionPickerV1

_LOCAL_COMMANDS = (
    "help", "question", "refresh", "sessions", "resume", "new", "close",
    "steer", "followup", "approve", "deny", "interrupt", "detach", "exit",
    "commands", "command-result",
    *MODEL_COMMANDS,
)
MAX_DRAFT_BYTES = 64 * 1024
MAX_SHELL_DRAFT_BYTES = 1024 * 1024
T = TypeVar("T")


class HostedMuxShellV1:
    """Own local editing, bounded request waiters and one logical attachment.

    No connection/process close capability is accepted. Cancellation of local
    waiters or detach cannot be converted into interrupt or application stop.
    """

    def __init__(
        self,
        client: AppServicePortV1,
        *,
        selector: MuxSelectorV1,
        product_id: str,
        scopes: tuple[tuple[SessionScopeV1, str], ...],
        close_timeout: float = 5.0,
        discovery_client: SessionDiscoveryPortV1 | None = None,
        execution_client: ExecutionPortV1 | None = None,
        exit_ends_application: bool = False,
        transcript_theme: ThemeResolver | None = None,
    ) -> None:
        if (
            type(exit_ends_application) is not bool
            or type(close_timeout) not in (float, int)
            or not 0 < close_timeout <= 20
            or not 1 <= len(scopes) <= 2
        ):
            raise ValueError("invalid hosted shell configuration")
        for scope, fingerprint in scopes:
            SessionOpenSpecV1(product_id, "validate", scope, fingerprint, "validate")
        if len({scope for scope, _ in scopes}) != len(scopes):
            raise ValueError("ambiguous hosted scope")
        self._client, self._selector = client, selector
        self._execution_client = (
            execution_client
            if execution_client is not None
            else getattr(client, "execution_client", None)
        )
        self.exit_ends_application = exit_ends_application
        self._product_id, self._scopes = product_id, dict(scopes)
        self._controller = HostedMuxControllerV1(
            client,
            selector=selector,
            execution_client=self._execution_client,
        )
        self._actions = ShellActions(self._failed)
        self._editors: dict[tuple[str, str, str], Composer] = {}
        self._execution_submissions: dict[
            ExecutionSubmissionKey, SubmissionRecoveryV1
        ] = {}
        self._completion = SlashCommandCompletionProvider(tuple(SlashCommand(name) for name in _LOCAL_COMMANDS))
        self._session_commands = HostedSessionCommandUI(self, _LOCAL_COMMANDS)
        self._completion_capabilities: ConversationCapabilities | None = None
        self.picker = SessionPickerV1(
            discovery_client,
            actions=self._actions,
            product_id=product_id,
            scopes=self._scopes,
            select=self._resume_selected,
        )
        self._start_task: asyncio.Task[HostedMuxState] | None = None
        self._close_task: asyncio.Task[None] | None = None
        self._detach_task: asyncio.Task[None] | None = None
        self._terminal_waiters: set[asyncio.Task[object]] = set()
        self._deadline: float | None = None
        self._timeout = close_timeout
        self._closing = self._settled = self._membership_pending = False
        self._prefix = False
        self._request_serial = 0
        self.notice = "cwd / user_home: /new <scope>; /help"
        self.exit_requested = False
        self.exit_code = 0
        self.screen = HostedMuxScreenV1(self, transcript_theme=transcript_theme)
        self._router = ConversationInputRouter(
            app=self.screen, should_exit=lambda _: False,
            is_local_command=lambda text: text.startswith("/") and not text.startswith("//"),
            submission_presentation="deferred",
        )

    @property
    def state(self) -> HostedMuxState:
        state = self._controller.state
        if state is None:
            raise RuntimeError("hosted shell is not attached")
        return state

    @property
    def pending_actions(self) -> int:
        return self._actions.pending

    @property
    def cleanup_pending(self) -> bool:
        return not self._settled

    async def start(
        self, *, settlement: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        if self._start_task is not None or self._closing:
            raise ValueError("hosted shell already started or closed")
        self._start_task = owned_task(self._controller.start)
        try:
            await asyncio.shield(self._start_task)
            if self._closing:
                raise ValueError("hosted shell closed")
            self._sync_editor()
            if any(window.running for window in self.state.windows):
                self.notice = (
                    "running; earlier partial output is not in the v1 snapshot"
                )
        except BaseException:
            await (self.close() if settlement is None else settlement())
            raise

    def handle(self, event: InputEvent) -> None:
        if self._closing or self.exit_requested or event.event_type == "release":
            return
        try:
            self.refresh_capability_completions()
            self._handle(event)
        except AppServiceError as error:
            self.notice = error.code.value
            if self.picker.visible:
                self.picker.status = self.notice
        except (ValueError, KeyError) as error:
            self.notice = (
                str(error)
                if str(error) in {"draft_limit", "action_queue_full"}
                else "invalid_or_unavailable_action"
            )
            if self.picker.visible:
                self.picker.status = self.notice

    def resize(self, width: int, height: int) -> None:
        self._router.width, self._router.height = width, height

    def start_terminal_waiter(
        self, operation: Callable[[], Coroutine[object, object, T]]
    ) -> asyncio.Task[T]:
        """Retain at most one input reader and one event poll under UI cleanup."""
        if (
            self._closing
            or sum(not task.done() for task in self._terminal_waiters) >= 2
        ):
            raise ValueError("terminal waiter capacity unavailable")
        task = owned_task(operation)
        self._terminal_waiters.add(task)
        task.add_done_callback(self._terminal_waiters.discard)
        return task

    def _handle(self, event: InputEvent) -> None:
        key = event.key if event.kind == "key" else ""
        if key == "ctrl+b":
            self._prefix = True
            return
        if self._prefix:
            self._prefix = False
            choice = event.text if event.kind == "text" else key
            if choice == "d":
                self.exit_requested = True
            elif choice in {"n", "p"}:
                self._select(choice == "n")
            elif choice.isdecimal() and 1 <= int(choice) <= len(self.state.windows):
                select_window(self.state, int(choice) - 1)
                self._sync_editor()
            return
        if self.picker.handle(event) or self.screen.handle_details(event):
            return
        if key == "ctrl+d" and not self.screen.composer.value:
            self.exit_requested = True
            return
        if key == "ctrl+v":
            self.notice = "image_paste_unavailable"
            return
        if key == "f3":
            self.screen.dismiss_details()
            self.picker.open()
            return
        if key == "f1":
            self.picker.dismiss()
            self.screen.show_help()
            return
        if key == "f2":
            self._target()
            self.picker.dismiss()
            self.screen.show_approval()
            return
        if key in {"tab", "shift+tab"} and not self.screen.composer.has_completions:
            self._select(key == "tab")
            return
        if key in {"pageUp", "pageDown"}:
            window = self.state.active_window
            if window is not None:
                end = (
                    len(window.records)
                    if window.scroll_anchor is None
                    else window.scroll_anchor
                )
                end = max(
                    1, min(len(window.records), end + (-8 if key == "pageUp" else 8))
                )
                window.scroll_anchor = None if end == len(window.records) else end
            return
        if self._membership_pending and self.state.active_window is None:
            self.notice = "member_pending: wait for the first Session"
            return
        before = self.screen.composer.value
        if event.kind in {"text", "paste"}:
            text = safe_text(event.text)
            self._check_draft(before + text)
            event = InputEvent(kind=event.kind, text=text)
        window = self.state.active_window
        # Rendering is not an authority barrier; route against the current
        # remote run fact even when no frame has been drawn since it changed.
        self.screen.state.active_started_at = 0.0 if window is not None and window.running else None
        if key == "enter":
            self._session_commands.preserve_typed_command()
        result = self._router.handle(event)
        try:
            self._set_draft(self.screen.composer.value)
        except ValueError:
            self.screen.composer.set_text(before)
            raise
        deferred_clear = False
        if result.kind == "local":
            self._command(result.text)
        elif result.kind == "prompt" or result.kind == "steer" or result.kind == "follow_up":
            text = result.text
            deferred_clear = self._turn(
                text[1:] if text.startswith("//") else text,
                mode=(
                    "start"
                    if result.kind == "prompt"
                    else "steer"
                    if result.kind == "steer"
                    else "followup"
                ),
            )
        elif result.kind == "abort":
            self._command("/interrupt")
        if result.kind in {"local", "prompt", "steer", "follow_up"} and not deferred_clear:
            self.screen.composer.add_history(self.screen.composer.value)
            self.screen.composer.clear()
            self._set_draft("")

    def _check_draft(self, text: str) -> None:
        size = len(text.encode("utf-8"))
        other = sum(
            len(item.draft.encode("utf-8"))
            for item in self.state.windows
            if item is not self.state.active_window
        )
        if size > MAX_DRAFT_BYTES or size + other > MAX_SHELL_DRAFT_BYTES:
            raise ValueError("draft_limit")

    def _set_draft(self, text: str) -> None:
        self._check_draft(text)
        if self.state.active_window is not None:
            set_active_draft(self.state, text)

    def _select(self, forward: bool) -> None:
        (select_next if forward else select_previous)(self.state)
        self._sync_editor()

    def _sync_editor(self) -> None:
        # A -> B -> A is still a new presentation binding. Accepted remote
        # actions keep running, but their old global notices cannot follow it.
        self._request_serial += 1
        self._session_commands.invalidate()
        self.screen.invalidate_binding()
        self.picker.dismiss()
        keys = {
            (self.state.mux_space_id, item.member_id, item.session_id)
            for item in self.state.windows
        }
        self._editors = {
            key: editor for key, editor in self._editors.items() if key in keys
        }
        window = self.state.active_window
        key = (
            (self.state.mux_space_id, window.member_id, window.session_id)
            if window
            else None
        )
        editor = self._editors.get(key) if key else None
        if editor is None:
            editor = Composer(max_undo_depth=16)
            editor.set_completion_provider(self._completion)
            if key is not None:
                self._editors[key] = editor
        draft = window.draft if window else ""
        if editor.value != draft:
            editor.set_text(draft)
        if editor is not self.screen.composer:
            self.screen.bind_editor(editor)
        self.refresh_capability_completions(force=True)
        # Explicit refresh retains local cursor/undo, never a stale completion
        # or prefix. Remote actions separately capture the full authority key.
        editor.clear_completion_items()
        self._router.replace_app(self.screen)

    def _resume_selected(self, spec: SessionOpenSpecV1) -> None:
        if self.state.snapshot_required:
            raise AppServiceError(AppErrorCodeV1.SNAPSHOT_REQUIRED)

        async def resume() -> HostedMuxState:
            state = await self._controller.open_member(spec)
            for index, window in enumerate(state.windows):
                if window.session_id == spec.session_id:
                    select_window(state, index)
                    break
            return state

        self._membership(resume)

    def current_capabilities(self) -> ConversationCapabilities:
        return project_capabilities(self.state, closing=self._closing,
            membership_pending=self._membership_pending,
            approval_presented=self.screen.approval_presented())

    def refresh_capability_completions(self, *, force: bool = False) -> None:
        capabilities = self.current_capabilities()
        if not force and capabilities == self._completion_capabilities:
            return
        operations: dict[str, ConversationOperation] = {
            "question": "approval_details", "steer": "steer", "followup": "follow_up",
            "approve": "approve", "deny": "deny", "interrupt": "interrupt",
        }
        commands = [SlashCommand(name) for name in (
            "help", "refresh", "sessions", "resume", "new", "close", "detach", "exit", "commands", "command-result",
        )]
        for name, operation in operations.items():
            entry = capabilities.get(operation, binding_key=capabilities.binding_key)
            if entry.availability != "unavailable":
                commands.append(SlashCommand(name, description=entry.reason))
        commands.extend(self._session_commands.completions())
        self._completion = SlashCommandCompletionProvider(tuple(commands))
        self._completion_capabilities = capabilities
        self.screen.composer.set_completion_provider(self._completion)

    def _target(self) -> tuple[HostedMuxState, HarnessWindowState]:
        state = self.state
        if state.snapshot_required or self._membership_pending:
            raise AppServiceError(AppErrorCodeV1.SNAPSHOT_REQUIRED)
        window = state.active_window
        if window is None:
            raise ValueError("no active member")
        return state, window

    def _turn(self, text: str, *, mode: ConversationMode = "start") -> bool:
        state, window = self._target()
        request_id = self._request_serial + 1
        draft_revision = window.draft_revision
        deferred_clear = submit_hosted_conversation_action(
            self._client, self._actions, state, window,
            current=lambda: None if self._closing else self.state,
            request_id=request_id, text=text, mode=mode,
            execution_client=self._execution_client,
            execution_submissions=self._execution_submissions,
            execution_acknowledged=lambda recovery: self._execution_acknowledged(
                state, window, text, draft_revision, recovery
            ),
        )
        self._request_serial = request_id
        return deferred_clear

    def _execution_acknowledged(
        self,
        state: HostedMuxState,
        window: HarnessWindowState,
        text: str,
        draft_revision: int,
        recovery: SubmissionRecoveryV1,
    ) -> None:
        key: ExecutionSubmissionKey = (window.identity, text)
        if self._execution_submissions.get(key) is recovery:
            del self._execution_submissions[key]
        current = self._controller.state
        if current is None or current.mux_space_id != state.mux_space_id:
            return
        target = next(
            (
                item
                for item in current.windows
                if item.member_id == window.member_id and item.identity == window.identity
            ),
            None,
        )
        if target is None:
            return
        editor = self._editors.get(
            (current.mux_space_id, target.member_id, target.session_id)
        )
        if editor is not None:
            editor.add_history(text)
        if target.draft_revision != draft_revision or target.draft != text:
            return
        target.draft = ""
        target.draft_revision += 1
        if editor is not None and editor.value == text:
            editor.clear()

    def _command(self, text: str) -> None:
        name = command_name(text)
        if name in MODEL_COMMANDS:
            if not self._session_commands.models_available:
                raise ValueError("unsupported action")
            self._session_commands.submit_model(name, text[len(name) + 1:].strip())
            return
        if name in {"commands", "command-result"} or name not in _LOCAL_COMMANDS:
            if self._session_commands.client is None and name not in _LOCAL_COMMANDS:
                raise ValueError("unsupported action")
            self._session_commands.submit(text)
            return
        parts = shlex.split(text)
        command, args = parts[0], parts[1:]
        if command in {"/detach", "/exit"} and not args:
            self.exit_requested = True
        elif command == "/help" and not args:
            self.screen.show_help()
        elif command == "/question" and not args:
            self._target()
            self.screen.show_approval()
        elif command == "/refresh" and not args:
            self._membership(self._controller.refresh_snapshot)
        elif command in {"/sessions", "/resume"} and len(args) <= 1:
            self.screen.dismiss_details()
            self.picker.open(args[0] if args else None)
        elif command in {"/new", "/resume"} and args:
            scope = SessionScopeV1("user_home" if args[0] == "global" else args[0])
            fingerprint = self._scopes[scope]
            if command == "/resume" and len(args) != 3:
                raise ValueError("resume requires explicit identity")
            spec = SessionOpenSpecV1(
                self._product_id,
                args[1] if command == "/resume" else token_hex(16),
                scope,
                fingerprint,
                "Resumed" if command == "/resume" else " ".join(args[1:]) or "Session",
                args[2] if command == "/resume" else None,
            )
            self._membership(lambda: self._controller.open_member(spec))
        elif command == "/close" and args == ["--yes"]:
            _, window = self._target()
            request = MuxMemberCloseV1(
                self._selector, window.member_id, close_session=True
            )

            async def close_member() -> HostedMuxState:
                await self._client.close_member(request)
                return await self._controller.refresh_snapshot()

            self._membership(close_member)
        elif command in {"/steer", "/followup"} and args:
            self._turn(" ".join(args), mode="steer" if command == "/steer" else "followup")
        elif command in {"/approve", "/deny", "/interrupt"} and not args:
            state, window = self._target()
            if command == "/interrupt":
                if not self._session_commands.interrupt(window):
                    self._turn("", mode="interrupt")
            else:
                if window.pending_interaction_id is None:
                    raise ValueError("no active interaction")
                if command == "/approve" and not self.screen.approval_presented():
                    self.screen.show_approval()
                    self.notice = "Present all approval details, Esc, then /approve"
                    return
                response = InteractionRespondV1(
                    state.attachment_id,
                    state.controller_generation,
                    window.member_id,
                    window.pending_interaction_id,
                    InteractionOutcomeV1.APPROVE
                    if command == "/approve"
                    else InteractionOutcomeV1.DENY,
                )
                self._respond_interaction(state, window, response)
        else:
            raise ValueError("unsupported action")

    def _respond_interaction(
        self, state: HostedMuxState, window: HarnessWindowState, response: InteractionRespondV1,
    ) -> None:
        request_id = self._request_serial + 1

        def target_key() -> tuple[object, ...]:
            return (
                state.mux_space_id, state.attachment_id, state.controller_generation,
                window.member_id, window.session_id,
                window.pending_interaction_id, window.pending_interaction_text,
            )

        key = target_key()

        async def respond() -> None:
            try:
                result = await self._client.respond_interaction(response)
                if type(result) is not AckV1:
                    raise ValueError("invalid request acknowledgement")
            except Exception as error:
                # ShellActions' fallback is deliberately global. Consume this
                # target-specific failure here even when its view has expired.
                # CancelledError still propagates to the original waiter owner;
                # no cancellation or replay is sent to accepted remote work.
                if (
                    not self._closing and not self._membership_pending
                    and self.state is state and not state.snapshot_required
                    and state.active_window is window
                    and self._request_serial == request_id and target_key() == key
                ):
                    self._failed(error)

        self._actions.submit(respond, control=True)
        # Failed publication leaves the prior request and draft untouched.
        self._request_serial = request_id

    def _membership(
        self, operation: Callable[[], Coroutine[object, object, HostedMuxState]]
    ) -> None:
        if self._membership_pending:
            raise ValueError("membership change pending")

        async def apply() -> HostedMuxState:
            try:
                result = await operation()
                self._sync_editor()
                self.notice = "cwd / user_home; /help"
                return result
            finally:
                self._membership_pending = False

        self._actions.submit(apply)
        self._membership_pending = True
        self._request_serial += 1
        self.screen.invalidate_binding()

    async def poll(self) -> None:
        if self._closing or self._membership_pending:
            return
        try:
            await self._controller.poll()
            self._session_commands.refresh()
            self.screen.approval_presented()  # Revoke receipts on observed invalidation, even with details closed.
            if self.state.snapshot_required:
                self.notice = "snapshot_required: /refresh"
            # Presentation retention does not delete canonical history.
            for window in self.state.windows:
                total = sum(
                    len(record.text.encode("utf-8")) for record in window.records
                )
                while len(window.records) > 256 or total > 512 * 1024:
                    total -= len(window.records.pop(0).text.encode("utf-8"))
                    window.scroll_anchor = None
                    self.notice = (
                        "local_history_window_limited; canonical history retained"
                    )
                if len(window.assistant_draft.encode("utf-8")) > 512 * 1024:
                    window.assistant_draft = window.assistant_draft[-128 * 1024 :]
                    self.notice = (
                        "local_stream_window_limited; canonical history retained"
                    )
        except AppServiceError as error:
            self._failed(error)

    def _failed(self, error: BaseException) -> None:
        self.notice = (
            error.code.value if isinstance(error, AppServiceError) else "action_failed"
        ) + "; outcome unknown, no retry"
        if (
            isinstance(error, AppServiceError)
            and error.code is AppErrorCodeV1.SERVICE_CLOSED
        ):
            self.exit_code, self.exit_requested = 1, True

    async def close(self) -> None:
        if self._settled:
            return
        self._closing = True
        self.picker.close()
        if self._deadline is None:
            self._deadline = asyncio.get_running_loop().time() + self._timeout
        if self._close_task is None or (
            self._close_task.done()
            and (
                self._close_task.cancelled() or self._close_task.exception() is not None
            )
        ):
            self._close_task = owned_task(self._close_once)
        await asyncio.shield(self._close_task)

    async def _close_once(self) -> None:
        assert self._deadline is not None
        waiters = tuple(self._terminal_waiters)
        for task in waiters:
            task.cancel()
        for task in waiters:
            await join(task, self._deadline, ignore_error=True)
        if self._start_task is not None:
            await join(self._start_task, self._deadline, ignore_error=True)
        await self._actions.close(self._deadline)
        if self._detach_task is None:
            self._detach_task = owned_task(self._controller.close)
        await join(self._detach_task, self._deadline)
        self._editors.clear()
        self._router.dispose()
        self.screen.bind_editor(Composer(max_undo_depth=16))
        self._settled = True


_MuxScopes = tuple[tuple[SessionScopeV1, str], ...]


class _MuxShellConnection(Protocol):
    @property
    def client(self) -> AppServicePortV1: ...

    @property
    def discovery_client(self) -> SessionDiscoveryPortV1 | None: ...

    @property
    def execution_client(self) -> ExecutionPortV1 | None: ...


class _ForegroundMuxScope(Protocol):
    @property
    def scope(self) -> SessionScopeV1: ...

    @property
    def fingerprint(self) -> str: ...


def bind_mux_connection_shell(
    *, product_id: str,
) -> Callable[[_MuxShellConnection, MuxSelectorV1, _MuxScopes], HostedMuxShellV1]:
    """Bind terminal presentation to a borrowed local or managed connection."""
    from ..conversation.theme import terminal_transcript_theme

    def build(
        connection: _MuxShellConnection, selector: MuxSelectorV1, scopes: _MuxScopes,
    ) -> HostedMuxShellV1:
        return HostedMuxShellV1(
            connection.client, selector=selector, product_id=product_id, scopes=scopes,
            discovery_client=connection.discovery_client, execution_client=connection.execution_client,
            transcript_theme=terminal_transcript_theme(),
        )

    return build


def bind_foreground_mux_shell(
    selector_type: type[MuxSelectorV1],
    *,
    product_id: str,
    read_scopes: Callable[[], _MuxScopes],
    read_execution: Callable[[], ExecutionPortV1 | None],
) -> Callable[[AppServicePortV1, MuxSpaceV1, SessionDiscoveryPortV1], HostedMuxShellV1]:
    """Bind the selected mux by id before the foreground terminal takes over."""
    from ..conversation.theme import terminal_transcript_theme

    def build(
        client: AppServicePortV1, selected: MuxSpaceV1, discovery: SessionDiscoveryPortV1,
    ) -> HostedMuxShellV1:
        return HostedMuxShellV1(
            client, selector=selector_type(mux_space_id=selected.mux_space_id),
            product_id=product_id, scopes=read_scopes(), discovery_client=discovery,
            close_timeout=20, execution_client=read_execution(), exit_ends_application=True,
            transcript_theme=terminal_transcript_theme(),
        )

    return build


def bind_foreground_mux_presentation(
    connection: _MuxShellConnection,
    *,
    product_id: str,
    read_launch_scopes: Callable[[], tuple[_ForegroundMuxScope, ...]],
) -> Callable[
    [type[MuxSelectorV1]],
    Callable[[AppServicePortV1, MuxSpaceV1, SessionDiscoveryPortV1], HostedMuxShellV1],
]:
    """Borrow live execution and discovery details after foreground startup."""
    return partial(
        bind_foreground_mux_shell, product_id=product_id,
        read_scopes=lambda: tuple((scope.scope, scope.fingerprint) for scope in read_launch_scopes()),
        read_execution=lambda: connection.execution_client,
    )


__all__ = [
    "HostedMuxShellV1", "bind_foreground_mux_presentation",
    "bind_foreground_mux_shell", "bind_mux_connection_shell",
]
