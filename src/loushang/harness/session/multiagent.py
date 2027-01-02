"""Session-owned adapters for the product-neutral multi-agent control plane."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Awaitable, Callable, Coroutine, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Generic, Literal, Protocol, TypeVar, cast

from loushang.ai.types import (
    AssistantMessage,
    ImagePart,
    Message,
    TextPart,
    ToolCall,
    ToolResultMessage,
    UserMessage,
)
from loushang.foundation.host_environment import (
    HostEnvironment,
    LocalHostEnvironmentProbe,
)
from loushang.harness.multiagent.context import (
    MappedHistoryMessage,
    SubagentContextFactory,
    SubagentContextPlan,
    TranscriptWatermark,
)
from loushang.harness.multiagent.control import MultiAgentControl
from loushang.harness.multiagent.run_handle import (
    HandleCloseResult,
    HandleDeliveryOutcome,
    RoundMode,
    SubagentDisposeResult,
    SubagentRoundDriver,
    SubagentRoundResult,
    SubagentRunHandle,
)
from loushang.harness.multiagent.types import (
    AgentCaller,
    AgentCompletionNotice,
    AgentInputMessage,
    AgentPath,
    AgentRecord,
    AgentRef,
    AgentTypeRegistry,
    AgentTypeSpec,
    ControlCaller,
    HostCaller,
    MultiAgentError,
    TerminalStatus,
)
from loushang.harness.runtime.execution import HostRuntime
from loushang.harness.runtime.input_queue import HostInputQueue
from loushang.harness.tools.multiagent import MultiAgentToolPack
from loushang.harness.tools.workspace.selection import platform_tool_names
from loushang.harness.transcript.profile import (
    AgentTranscriptProfile,
    context_item_to_model_message,
)
from loushang.harness.transcript.session_images import hydrate_session_message_images
from loushang.harness.transcript.types import ApplicationMessage, SessionImagePart

PayloadT = TypeVar("PayloadT")
SessionT = TypeVar("SessionT")
CleanupT = TypeVar("CleanupT")

NoticeWakePolicy = Literal["queue_only", "wake_if_idle", "discard"]
InputActivityKind = Literal["message", "completion_notice", "steered", "cleared"]
_AGENT_HISTORY_MESSAGE_TYPES = (UserMessage, AssistantMessage, ToolResultMessage)


@dataclass(frozen=True, slots=True)
class AgentInputActivity:
    sequence: int
    kind: InputActivityKind
    message_id: str | None
    sender_path: str | None = None


@dataclass(frozen=True, slots=True)
class AgentInputWaitOutcome:
    activity: AgentInputActivity | None
    timed_out: bool = False


class AgentInputActivityPort(Protocol):
    async def wait_for_activity(
        self,
        *,
        after_sequence: int | None = None,
        timeout: float | None = None,
    ) -> AgentInputWaitOutcome: ...


MessagePayloadBuilder = Callable[[AgentInputMessage], PayloadT]
NoticeTextComposer = Callable[[AgentCompletionNotice], str]
MailboxSubmitter = Callable[[PayloadT], object]


class AgentInputFacade(Generic[PayloadT]):
    """Add source/activity semantics without duplicating HostInputQueue."""

    def __init__(
        self,
        *,
        queue: HostInputQueue[PayloadT],
        build_payload: MessagePayloadBuilder[PayloadT],
        submit_mailbox: MailboxSubmitter[PayloadT],
        compose_notice: NoticeTextComposer | None = None,
    ) -> None:
        self._queue = queue
        self._build_payload = build_payload
        self._compose_notice = compose_notice or standard_completion_notice_text
        self._submit_mailbox = submit_mailbox
        self._sequence = 0
        self._last_activity: AgentInputActivity | None = None
        self._waiters: set[asyncio.Future[AgentInputActivity]] = set()

    @property
    def queue(self) -> HostInputQueue[PayloadT]:
        return self._queue

    @property
    def activity_sequence(self) -> int:
        return self._sequence

    def enqueue_message(self, message: AgentInputMessage) -> AgentInputActivity:
        payload = self._build_payload(message)
        sender_path = (
            str(message.sender.ref.path)
            if isinstance(message.sender, AgentCaller)
            else None
        )
        if message.kind == "mailbox":
            self._enqueue_mailbox(payload)
            return self._publish_activity(
                "completion_notice", message.message_id, sender_path=sender_path
            )
        self._queue.enqueue(message.kind, text=message.text, payload=payload)
        return self._publish_activity(
            "message", message.message_id, sender_path=sender_path
        )

    def enqueue_notice(
        self,
        notice: AgentCompletionNotice,
    ) -> AgentInputActivity:
        message = completion_notice_to_message(
            notice,
            text=self._compose_notice(notice),
        )
        return self.enqueue_message(message)

    def clear(self) -> None:
        self._queue.clear()
        self._publish_activity("cleared", None)

    def notify_steered(self, message_id: str | None = None) -> AgentInputActivity:
        """Wake waiters when the Product's existing user-steer path is used."""

        return self._publish_activity("steered", message_id)

    def _enqueue_mailbox(self, payload: PayloadT) -> None:
        self._submit_mailbox(payload)

    async def wait_for_activity(
        self,
        *,
        after_sequence: int | None = None,
        timeout: float | None = None,
    ) -> AgentInputWaitOutcome:
        observed = self._sequence if after_sequence is None else after_sequence
        if self._last_activity is not None and self._sequence > observed:
            return AgentInputWaitOutcome(self._last_activity)

        loop = asyncio.get_running_loop()
        waiter: asyncio.Future[AgentInputActivity] = loop.create_future()
        self._waiters.add(waiter)
        try:
            activity = await asyncio.wait_for(asyncio.shield(waiter), timeout=timeout)
            return AgentInputWaitOutcome(activity)
        except TimeoutError:
            return AgentInputWaitOutcome(None, timed_out=True)
        finally:
            self._waiters.discard(waiter)
            if not waiter.done():
                waiter.cancel()

    def _publish_activity(
        self,
        kind: InputActivityKind,
        message_id: str | None,
        *,
        sender_path: str | None = None,
    ) -> AgentInputActivity:
        self._sequence += 1
        activity = AgentInputActivity(
            self._sequence, kind, message_id, sender_path=sender_path
        )
        self._last_activity = activity
        for waiter in tuple(self._waiters):
            if not waiter.done():
                waiter.set_result(activity)
        return activity


RoundOperation = Callable[[int, RoundMode], Awaitable[SubagentRoundResult]]


class SessionSubagentDriver(Generic[PayloadT]):
    """Reuse HostRuntime and HostInputQueue behind the RunHandle driver seam."""

    def __init__(
        self,
        *,
        input_facade: AgentInputFacade[PayloadT],
        run_round: RoundOperation,
        host_runtime: HostRuntime[SubagentRoundResult],
    ) -> None:
        self._input = input_facade
        self._run_round = run_round
        self._host = host_runtime

    @property
    def input_facade(self) -> AgentInputFacade[PayloadT]:
        return self._input

    def deliver(self, message: AgentInputMessage) -> None:
        self._input.enqueue_message(message)

    async def run_round(
        self,
        *,
        round_id: int,
        mode: RoundMode,
    ) -> SubagentRoundResult:
        return await self._host.run(
            lambda: self._run_round(round_id, mode),
            run_id=f"agent-round-{round_id}",
        )

    def abort(self) -> None:
        self._host.abort()

    async def dispose(self) -> SubagentDisposeResult:
        await self._host.dispose()
        return SubagentDisposeResult()


@dataclass(frozen=True, slots=True)
class SessionSubagentRequest:
    record: AgentRecord
    parent: AgentRecord
    agent_type: AgentTypeSpec
    context_plan: SubagentContextPlan[Any] | None = None


@dataclass(frozen=True, slots=True)
class SessionSubagentBinding:
    """Explicit Product binding for one session-owned child agent."""

    driver: SubagentRoundDriver
    input_activity: AgentInputActivityPort | None = None
    workspace_ref: str | None = None

    def __post_init__(self) -> None:
        if self.workspace_ref is not None and not self.workspace_ref.strip():
            raise ValueError("workspace_ref must be non-empty when provided")


class SessionSubagentFactory(Protocol):
    async def create(
        self,
        request: SessionSubagentRequest,
    ) -> SessionSubagentBinding: ...


class SessionSubagentCreationError(RuntimeError):
    """Creation failed with resources still owned by the original child driver.

    Retain owner and retry owner.dispose(). SessionMultiAgentRuntime registers
    it as a cleanup-only handle so session disposal also keeps this obligation.
    """

    def __init__(
        self,
        owner: SubagentRoundDriver,
        error: BaseException,
        cleanup_error: BaseException,
        *,
        ref: AgentRef | None = None,
    ):
        super().__init__(
            f"child session construction cleanup pending{f' for {ref}' if ref else ''}; "
            "inspect list_agents and retry close_agent for the retained child"
        )
        self.owner, self.error, self.cleanup_error = owner, error, cleanup_error
        self.ref = ref
        self.tool_result_details = {
            "code": "agent_creation_cleanup_pending",
            "agent_ref": str(ref) if ref else None,
            "creation_error": {"type": type(error).__name__, "message": str(error)},
            "cleanup_error": {
                "type": type(cleanup_error).__name__,
                "message": str(cleanup_error),
            },
            "retry": {"tool": "close_agent", "arguments": {"target": str(ref.path)}}
            if ref
            else {"tool": "list_agents"},
        }


class RootAgentInput(Protocol):
    def enqueue_message(self, message: AgentInputMessage) -> object: ...

    def enqueue_notice(
        self,
        notice: AgentCompletionNotice,
    ) -> object: ...


@dataclass(frozen=True, slots=True)
class SessionTreeCloseResult:
    closed: tuple[AgentRecord, ...]
    dispose_errors: tuple[tuple[AgentRef, Exception], ...] = ()


class SessionMultiAgentRuntime:
    """Own live handles for exactly one Product session."""

    def __init__(
        self,
        *,
        control: MultiAgentControl,
        child_factory: SessionSubagentFactory,
        root_input: RootAgentInput | None = None,
        root_is_active: Callable[[], bool] | None = None,
        root_notice_wake: Callable[[], Awaitable[object] | object] | None = None,
        notice_wake_policy: NoticeWakePolicy = "queue_only",
    ) -> None:
        if notice_wake_policy not in {"queue_only", "wake_if_idle", "discard"}:
            raise ValueError(f"unsupported notice wake policy: {notice_wake_policy}")
        self.control = control
        self._child_factory = child_factory
        self._root_input = root_input
        self._root_is_active = root_is_active
        self._root_notice_wake = root_notice_wake
        self._notice_wake_policy = notice_wake_policy
        self._handles: dict[AgentRef, SubagentRunHandle] = {}
        self._inputs: dict[AgentRef, AgentInputActivityPort] = {}
        if isinstance(root_input, AgentInputFacade):
            self._inputs[control.root_ref] = root_input
        self._operation_lock = asyncio.Lock()
        self._notice_tasks: set[asyncio.Task[None]] = set()
        self._cleanup_tasks: set[asyncio.Task[Any]] = set()
        self._closed = False
        self._disposing = False
        self._unsubscribe_notices = control.subscribe_notices(self._on_notice)

    async def spawn_child(
        self,
        *,
        caller: ControlCaller,
        parent_path: AgentPath,
        name: str,
        agent_type: str,
        initial_prompt: str,
        context_plan: SubagentContextPlan[Any] | None = None,
    ) -> AgentRecord:
        if not initial_prompt.strip():
            raise ValueError("initial child prompt must be non-empty")
        async with self._operation_lock:
            self._require_open_runtime()
            if any(
                handle.is_closing
                and self.control.registry.get(ref) is not None
                and (parent_path == ref.path or parent_path.is_descendant_of(ref.path))
                for ref, handle in self._handles.items()
            ):
                raise MultiAgentError(
                    "agent_not_addressable", "parent subtree is closing"
                )
            record = self.control.spawn(
                caller=caller,
                parent_path=parent_path,
                name=name,
                agent_type=agent_type,
            )
            if record.parent_ref is None:
                self.control.commit_closed(record.ref)
                raise RuntimeError("a child spawn must have a parent")
            parent = self.control.registry.get(record.parent_ref)
            spec = self.control.agent_type(agent_type)
            if parent is None or spec is None:
                self.control.commit_closed(record.ref)
                raise RuntimeError("spawn admission lost its parent or agent type")
            driver: SubagentRoundDriver | None = None
            try:
                binding = await self._child_factory.create(
                    SessionSubagentRequest(
                        record=record,
                        parent=parent,
                        agent_type=spec,
                        context_plan=context_plan,
                    )
                )
                driver = binding.driver
                handle = SubagentRunHandle(
                    ref=record.ref,
                    control=self.control,
                    driver=driver,
                )
                self._handles[record.ref] = handle
                if binding.workspace_ref is not None:
                    self.control.bind_workspace(
                        record.ref,
                        workspace_ref=binding.workspace_ref,
                    )
                if binding.input_activity is not None:
                    self._inputs[record.ref] = binding.input_activity
                intent = self.control.route_message(
                    caller=caller,
                    target=record.path,
                    text=initial_prompt,
                )
                await handle.deliver(intent.message)
                current = self.control.registry.get(record.ref)
                assert current is not None
                return current
            except BaseException as error:
                if isinstance(error, SessionSubagentCreationError):
                    self._handles[record.ref] = SubagentRunHandle(
                        ref=record.ref,
                        control=self.control,
                        driver=error.owner,
                        cleanup_only=True,
                    )
                    if error.ref != record.ref:
                        raise SessionSubagentCreationError(
                            error.owner,
                            error.error,
                            error.cleanup_error,
                            ref=record.ref,
                        ) from error
                    raise
                cleanup_handle = self._handles.get(record.ref)
                if cleanup_handle is None and driver is not None:
                    cleanup_handle = SubagentRunHandle(
                        ref=record.ref,
                        control=self.control,
                        driver=driver,
                        cleanup_only=True,
                    )
                    self._handles[record.ref] = cleanup_handle
                if cleanup_handle is None:
                    self.control.commit_closed(record.ref)
                else:
                    result = await self._await_cleanup(
                        self._close_registered_handle(record.ref, cleanup_handle)
                    )
                    if (
                        result.record.status != "closed"
                        and result.dispose_error is not None
                    ):
                        assert driver is not None
                        raise SessionSubagentCreationError(
                            driver, error, result.dispose_error, ref=record.ref
                        ) from error
                raise

    async def send_message(
        self,
        *,
        caller: ControlCaller,
        target: str | AgentPath,
        text: str,
        kind: Literal["follow_up", "steering"] = "follow_up",
        references: tuple[str, ...] = (),
    ) -> HandleDeliveryOutcome:
        self._require_open_runtime()
        intent = self.control.route_message(
            caller=caller,
            target=target,
            text=text,
            kind=kind,
            references=references,
        )
        if intent.message.recipient_ref == self.control.root_ref:
            if self._root_input is None:
                raise MultiAgentError(
                    "agent_endpoint_unavailable",
                    "the root session input is not bound",
                )
            self._root_input.enqueue_message(intent.message)
            return HandleDeliveryOutcome(
                recipient_ref=self.control.root_ref,
                round_id=0,
                triggered_new_round=False,
            )
        return await self._require_handle(intent.message.recipient_ref).deliver(
            intent.message
        )

    async def await_terminal(
        self,
        *,
        caller: ControlCaller,
        target: AgentPath,
        timeout: float | None = None,
    ) -> AgentRecord:
        record = self.control.authorize_control(caller=caller, target=target)
        return await self._require_handle(record.ref).await_terminal(timeout=timeout)

    async def await_completion(
        self,
        *,
        caller: ControlCaller,
        target: AgentPath,
        timeout: float | None = None,
    ) -> AgentCompletionNotice:
        """Await one child round and expose its terminal payload to the Host."""

        record = await self.await_terminal(
            caller=caller,
            target=target,
            timeout=timeout,
        )
        notice = self.control.completion_notice(
            record.ref,
            round_id=record.round_id,
        )
        if notice is None:
            raise RuntimeError(
                f"agent {record.ref} reached {record.status} without a completion notice"
            )
        return notice

    def read_completion_notice(
        self,
        *,
        caller: AgentCaller,
        ref: AgentRef,
        round_id: int,
    ) -> AgentCompletionNotice:
        """Read a completed round without starting another child turn."""

        self._require_open_runtime()
        return self.control.read_completion_notice(
            caller=caller, ref=ref, round_id=round_id
        )

    async def wait_for_input(
        self,
        *,
        caller: AgentCaller,
        after_sequence: int,
        timeout: float | None = None,
    ) -> AgentInputWaitOutcome:
        record = self.control.authorize_control(
            caller=caller,
            target=caller.ref.path,
        )
        input_facade = self._inputs.get(record.ref)
        if input_facade is None:
            raise MultiAgentError(
                "agent_input_unavailable",
                f"agent has no observable input facade: {record.path}",
            )
        return await input_facade.wait_for_activity(
            after_sequence=after_sequence,
            timeout=timeout,
        )

    async def interrupt_agent(
        self,
        *,
        caller: ControlCaller,
        target: AgentPath,
    ) -> AgentRecord:
        record = self.control.authorize_control(caller=caller, target=target)
        if record.path == AgentPath.root():
            raise MultiAgentError(
                "root_lifecycle_owned",
                "the root agent is interrupted by its Product session",
            )
        return await self._require_handle(record.ref).interrupt()

    def list_agents(
        self,
        *,
        caller: ControlCaller,
    ) -> tuple[AgentRecord, ...]:
        return self.control.list_agents(caller=caller)

    async def close_agent(
        self,
        *,
        caller: ControlCaller,
        target: AgentPath,
    ) -> SessionTreeCloseResult:
        if target == AgentPath.root():
            raise MultiAgentError(
                "root_lifecycle_owned",
                "the root agent is closed by its Product session",
            )
        return await self._await_cleanup(self._close_tree(caller, target))

    async def close_owned_children(self) -> SessionTreeCloseResult:
        """Release every child before /new, /resume, or session disposal."""

        return await self._await_cleanup(
            self._close_tree(HostCaller(), AgentPath.root())
        )

    async def _close_tree(
        self,
        caller: ControlCaller,
        target: AgentPath,
    ) -> SessionTreeCloseResult:
        # The owner task holds the lock, plan and bookkeeping. Cancellation of
        # an external waiter must not detach a closed incarnation from cleanup.
        async with self._operation_lock:
            plan = tuple(
                record
                for record in self.control.plan_close_tree(
                    caller=caller,
                    target=target,
                )
                if record.path != AgentPath.root()
            )
            result = await self._close_plan(plan)
            if target == AgentPath.root():
                await self.drain_notice_deliveries()
            return result

    async def _await_cleanup(
        self, operation: Coroutine[Any, Any, CleanupT]
    ) -> CleanupT:
        task = asyncio.create_task(operation, name="session-children:cleanup")
        self._cleanup_tasks.add(task)
        task.add_done_callback(self._cleanup_finished)
        return await asyncio.shield(task)

    def _cleanup_finished(self, task: asyncio.Task[Any]) -> None:
        self._cleanup_tasks.discard(task)
        if not task.cancelled():
            task.exception()

    async def _close_registered_handle(
        self,
        ref: AgentRef,
        handle: SubagentRunHandle,
    ) -> HandleCloseResult:
        result = await handle.close()
        if result.record.status == "closed":
            self._handles.pop(ref, None)
            self._inputs.pop(ref, None)
        return result

    async def dispose(self) -> SessionTreeCloseResult:
        if self._closed:
            return SessionTreeCloseResult(())
        self._disposing = True
        result = await self.close_owned_children()
        if result.dispose_errors:
            raise ExceptionGroup(
                "child sessions still require cleanup",
                [error for _, error in result.dispose_errors],
            )
        self._closed = True
        self._unsubscribe_notices()
        await self.drain_notice_deliveries()
        return result

    async def drain_notice_deliveries(self) -> None:
        while self._notice_tasks:
            tasks = tuple(self._notice_tasks)
            await asyncio.gather(
                *(asyncio.shield(task) for task in tasks),
                return_exceptions=True,
            )
            # A gather over already-finished tasks may return without yielding
            # long enough for their done callbacks to run. Remove the observed
            # snapshot directly so draining cannot spin on completed tasks.
            self._notice_tasks.difference_update(tasks)

    async def _close_plan(
        self,
        plan: tuple[AgentRecord, ...],
    ) -> SessionTreeCloseResult:
        closed: list[AgentRecord] = []
        errors: list[tuple[AgentRef, Exception]] = []
        for planned in plan:
            handle = self._handles.get(planned.ref)
            if handle is not None:
                handle.begin_close()
        for planned in plan:
            handle = self._handles.get(planned.ref)
            if handle is None:
                transition = self.control.commit_closed(planned.ref)
                if transition.record is not None:
                    closed.append(transition.record)
                continue
            result = await self._close_registered_handle(planned.ref, handle)
            if result.record.status == "closed":
                closed.append(result.record)
            if result.dispose_error is not None:
                errors.append((planned.ref, result.dispose_error))
            if result.record.status != "closed":
                # A child still owns resources. Do not release its ancestors.
                break
        return SessionTreeCloseResult(tuple(closed), tuple(errors))

    def _on_notice(self, notice: AgentCompletionNotice) -> None:
        if self._closed or self._notice_wake_policy == "discard":
            return
        if notice.recipient_ref == self.control.root_ref:
            if self._root_input is not None:
                root_active = (
                    self._root_is_active is not None and self._root_is_active()
                )
                self._root_input.enqueue_notice(notice)
                if (
                    self._notice_wake_policy == "wake_if_idle"
                    and self._root_notice_wake is not None
                    and not root_active
                ):
                    result = self._root_notice_wake()
                    if inspect.isawaitable(result):
                        self._schedule_notice_operation(
                            result,
                            name=f"subagent:root:notice-{notice.notice_id}",
                        )
            return
        handle = self._handles.get(notice.recipient_ref)
        if handle is None:
            return
        message = completion_notice_to_message(notice)
        operation = (
            handle.deliver(message)
            if self._notice_wake_policy == "wake_if_idle"
            else handle.enqueue(message)
        )
        self._schedule_notice_operation(
            operation,
            name=f"subagent:{notice.recipient_ref}:notice-{notice.notice_id}",
        )

    def _schedule_notice_operation(
        self,
        operation: Awaitable[object],
        *,
        name: str,
    ) -> None:
        async def deliver() -> None:
            await operation

        task = asyncio.create_task(
            deliver(),
            name=name,
        )
        self._notice_tasks.add(task)
        task.add_done_callback(self._notice_delivery_done)

    def _notice_delivery_done(
        self,
        task: asyncio.Task[None],
    ) -> None:
        self._notice_tasks.discard(task)
        if not task.cancelled():
            task.exception()

    def _require_handle(self, ref: AgentRef) -> SubagentRunHandle:
        handle = self._handles.get(ref)
        if handle is None:
            raise MultiAgentError(
                "agent_endpoint_unavailable",
                f"agent has no live session handle: {ref}",
            )
        return handle

    def _require_open_runtime(self) -> None:
        if self._closed or self._disposing:
            raise RuntimeError("session multi-agent runtime is disposing or disposed")


def build_agent_session_input_facade(
    session: object,
) -> AgentInputFacade[ApplicationMessage]:
    """Bind standard multi-agent input to one structurally compatible Agent session."""

    bound = cast(Any, session)
    queue = bound.runtime.queue
    mailbox = getattr(queue, "queue_mailbox_message", None)
    submit_mailbox = (
        cast(Callable[[ApplicationMessage], object], mailbox)
        if callable(mailbox)
        else queue.input_queue.append_next_turn
    )
    return AgentInputFacade(
        queue=queue.input_queue,
        build_payload=agent_input_application_message,
        submit_mailbox=submit_mailbox,
    )


def render_agent_type_catalog(
    agent_types: AgentTypeRegistry,
    *,
    role_descriptions: Mapping[str, str],
    default_description: str,
    host_environment: HostEnvironment | None = None,
) -> str:
    """Describe admitted roles with the same tool names used by the child runtime."""
    host = host_environment or LocalHostEnvironmentProbe().detect()
    return "\n".join(
        f"- `{spec.name}`: {role_descriptions.get(spec.name, default_description)}; "
        f"tools: {', '.join(platform_tool_names(spec.allowed_tools, host)) or 'none'}; "
        f"maximum open children: {spec.maximum_children}"
        for spec in agent_types.values()
    )


def render_multiagent_collaboration_prompt(
    agent_types: AgentTypeRegistry,
    *,
    role_descriptions: Mapping[str, str],
    default_description: str,
    host_environment: HostEnvironment | None = None,
) -> str:
    """Describe the Session's tool protocol, child lifecycle and admitted roles."""
    return (
        "## Multi-agent collaboration\n\n"
        "You may delegate focused work to session-owned child agents with "
        "`spawn_agent`. Spawning is asynchronous: use `wait_agent` to wait for "
        "new collaboration activity, `get_agent_result` to read a truncated "
        "child report using the exact path, incarnation, and round_id from its "
        "completion notice, `list_agents` to inspect the visible tree, "
        "and `send_message` for a follow-up. Use `interrupt_agent` or "
        "`close_agent` only for agents you own. Child completion notices enter "
        "your system mailbox, separate from editable follow-up and steering input "
        "queues, and must be synthesized into your answer. A successful "
        "`spawn_agent` call returns the canonical child path. A failed spawn "
        "does not establish a running task and may retain a cleanup-only child. "
        "Do not claim it succeeded; do not wait for it, and do not invent a path "
        "to close. Inspect the structured error "
        "and `list_agents`; use `close_agent` on the reported original child "
        "to retry cleanup before reusing its capacity.\n\n"
        "Choose an agent type whose listed tools cover the delegated task. "
        "A completed child run means that its model turn ended; it is not proof "
        "that the requested task succeeded. Completed, failed, and interrupted "
        "children remain open, addressable, and count against open-child limits "
        "until `close_agent` releases them. Reuse an existing child with "
        "`send_message` when continuity is useful. After one-shot fan-out and "
        "aggregation, close children that are no longer needed. If spawning "
        "reaches a limit, list the tree, then reuse or close an existing child "
        "before retrying. Verify that each child returned the requested evidence "
        "before aggregating it. Preserve result provenance: "
        "never attribute a root fallback, a different child result, or a new "
        "computation to the original child. If required results are missing, "
        "delegate again to a capable type or report the result as incomplete. "
        "For shared implementation work, assign each child explicit ownership "
        "of files or responsibility and run children concurrently only when "
        "their write scopes are disjoint. Tell each shared worker that it is not "
        "alone in the worktree, must not revert others' edits, and must adapt to "
        "concurrent changes. Do not edit an assigned file in the parent while "
        "its worker is running.\n\n"
        "Admitted child types:\n"
        + render_agent_type_catalog(
            agent_types, role_descriptions=role_descriptions,
            default_description=default_description, host_environment=host_environment,
        )
    )


def bind_agent_session_multiagent(
    session: object,
    *,
    child_factory: SessionSubagentFactory,
    agent_types: AgentTypeRegistry,
    agent_type_hints: Mapping[str, str] | None = None,
    register_tools: bool = False,
    product_label: str = "Agent",
) -> SessionMultiAgentRuntime:
    """Bind the shared control plane to one standard live Agent session."""

    bound = cast(Any, session)
    if getattr(bound, "multiagent_runtime", None) is not None:
        raise RuntimeError(f"{product_label} multi-agent runtime is already installed")
    input_facade = build_agent_session_input_facade(bound)
    runtime = SessionMultiAgentRuntime(
        control=MultiAgentControl(agent_types=agent_types),
        child_factory=child_factory,
        root_input=input_facade,
        root_is_active=lambda: bool(bound.runtime.is_active),
        notice_wake_policy="queue_only",
    )
    bound.multiagent_input = input_facade
    bound.multiagent_runtime = runtime
    if register_tools:
        pack = MultiAgentToolPack(
            runtime=runtime,
            caller=AgentCaller(runtime.control.root_ref),
            agent_type_options={
                spec.name: (
                    agent_type_hints.get(spec.name, "")
                    if agent_type_hints is not None
                    else ""
                )
                for spec in agent_types.values()
            },
        )
        bound.register_runtime_tools(
            pack.definitions(),
            activate=True,
            source_info={"pack": "harness.multiagent"},
        )
        bound.multiagent_tool_pack = pack
    return runtime


def agent_input_application_message(message: AgentInputMessage) -> ApplicationMessage:
    """Project routed multi-agent input into the standard Agent transcript shape."""

    sender = (
        str(message.sender.ref.path)
        if isinstance(message.sender, AgentCaller)
        else "host"
    )
    return ApplicationMessage(
        application_message_id=message.message_id,
        custom_type=(
            "harness.multiagent.completion_notice"
            if message.message_id.startswith("completion:")
            else "harness.multiagent.message"
        ),
        content=message.text,
        timestamp=0.0,
        display=False,
        details={
            "sender": sender,
            "recipient": str(message.recipient_ref.path),
            "references": list(message.references),
        },
        origin="harness.multiagent",
        delivery_mode=("next_turn" if message.kind == "mailbox" else message.kind),
    )


def install_agent_forked_history(
    session: object,
    plan: SubagentContextPlan[Any] | None,
    *,
    invalid_message: str = "Agent history must contain canonical Agent messages",
) -> None:
    """Install a validated, canonical Agent history on a child session."""

    if plan is None or not plan.history.messages:
        return
    messages: list[Message] = []
    for message in plan.history.messages:
        if not isinstance(message, _AGENT_HISTORY_MESSAGE_TYPES):
            raise TypeError(invalid_message)
        messages.append(message)
    cast(Any, session).agent.state.set_messages(messages)


def project_agent_round_result(
    messages: Sequence[Message],
    *,
    missing_response: str = "Child agent produced no assistant response.",
    completed_response: str = "Child agent completed.",
    summary_limit: int = 1000,
) -> SubagentRoundResult:
    """Project canonical Agent messages into one multi-agent round result."""

    assistant_messages = tuple(
        message for message in messages if isinstance(message, AssistantMessage)
    )
    if not assistant_messages:
        return SubagentRoundResult(status="failed", final_message=missing_response)

    final = assistant_messages[-1]
    text = _assistant_text(final)
    status: TerminalStatus
    if final.stop_reason == "aborted":
        status = "interrupted"
    elif final.error_message is not None or final.stop_reason == "error":
        status = "failed"
    else:
        status = "completed"
    final_message = final.error_message or text or completed_response
    return SubagentRoundResult(
        status=status,
        final_message=final_message,
        summary=_summary(final_message, limit=summary_limit),
        latest_input_tokens=(
            int(final.usage.input or 0) + int(final.usage.cache_read or 0)
        ),
        output_tokens=sum(
            int(message.usage.output or 0) for message in assistant_messages
        ),
        tool_uses=sum(
            isinstance(part, ToolCall)
            for message in assistant_messages
            for part in message.content
        ),
    )


def _assistant_text(message: AssistantMessage) -> str:
    return "".join(
        part.text for part in message.content if isinstance(part, TextPart)
    ).strip()


def _summary(value: str, *, limit: int) -> str:
    normalized = " ".join(value.split())
    return normalized if len(normalized) <= limit else f"{normalized[: limit - 1]}…"


def completion_notice_to_message(
    notice: AgentCompletionNotice,
    *,
    text: str | None = None,
) -> AgentInputMessage:
    references = tuple(
        value
        for value in (
            notice.workspace_ref,
            notice.change_set_ref,
            *notice.artifact_refs,
        )
        if value is not None
    )
    return AgentInputMessage(
        message_id=f"completion:{notice.notice_id}",
        sender=AgentCaller(notice.sender_ref),
        recipient_ref=notice.recipient_ref,
        kind="mailbox",
        text=text or standard_completion_notice_text(notice),
        references=references,
    )


def standard_completion_notice_text(notice: AgentCompletionNotice) -> str:
    headline = (
        f"{notice.sender_ref.path} {notice.terminal.status} (round {notice.round_id})."
    )
    final_message = notice.terminal.final_message
    if len(final_message) <= 1000:
        return f"{headline}\n{final_message}" if final_message else headline
    preview = notice.summary or _summary(final_message, limit=1000)
    preview = _summary(preview, limit=1000)
    reference = (
        f'get_agent_result(path="{notice.sender_ref.path}", '
        f"incarnation={notice.sender_ref.incarnation}, "
        f"round_id={notice.round_id})"
    )
    return f"{headline}\n[Report truncated] {reference}\n{preview}"


BeforeReleaseHook = Callable[
    [SessionT, SessionT | None, object],
    Awaitable[None] | None,
]
RuntimeResolver = Callable[[SessionT], SessionMultiAgentRuntime | None]


def compose_multiagent_before_release(
    *,
    resolve_runtime: RuntimeResolver[SessionT],
    existing: BeforeReleaseHook[SessionT] | None = None,
) -> BeforeReleaseHook[SessionT]:
    """Chain child-tree release into the existing lifecycle hook seam."""

    async def before_release(
        session: SessionT,
        target_session: SessionT | None,
        transition: object,
    ) -> None:
        runtime = resolve_runtime(session)
        if runtime is not None:
            await runtime.dispose()
        if existing is not None:
            result = existing(session, target_session, transition)
            if result is not None:
                await result

    return before_release


class AgentSessionHistorySource:
    def __init__(self, manager, blobs, *, detach_message, error_type=ValueError):
        self.manager, self.blobs = manager, blobs
        self.error_type = error_type
        self.detach_message = detach_message

    def records_to(self, record_id):
        records = self.manager.get_branch(record_id)
        if not records or records[-1].record_id != record_id:
            raise self.error_type("inherited history watermark unavailable")
        profile = AgentTranscriptProfile.default()
        if any(
            (r.kind, r.payload_version) not in profile.payload_codecs.registered_keys
            for r in records
        ):
            raise self.error_type("unsupported inherited Transcript record")
        projection = profile.replay_projection(records)
        selected = []
        for item in projection.items:
            hydrated = hydrate_session_message_images(item, self.blobs)
            content = getattr(item, "content", None)
            if isinstance(content, list):
                after = getattr(hydrated, "content", ())
                if any(
                    isinstance(part, SessionImagePart)
                    and not isinstance(after[index], ImagePart)
                    for index, part in enumerate(content)
                ):
                    raise self.error_type("inherited image could not be preserved")
            message = context_item_to_model_message(hydrated)
            if message is None:
                raise self.error_type("unsupported inherited context message")
            # Original codecs detach nested mutable tool arguments/content too.
            detached = self.detach_message(message)
            selected.append(
                MappedHistoryMessage(detached, isinstance(detached, UserMessage))
            )
        return tuple(selected)


def build_agent_context_plan(
    *,
    session,
    blobs,
    choice,
    system_prompt,
    allowed_tools,
    detach_message,
    watermark=None,
    error_type=ValueError,
):
    """Read the exact parent history through the existing fork/context factory."""
    manager = session.session_manager
    if manager.header.conversation_id != session.session_id:
        raise error_type("parent history Session identity mismatch")
    if choice.mode == "inherit":
        watermark = watermark or manager.get_leaf_id()
        if not watermark:
            raise error_type("inherit requires a committed parent watermark")
    else:
        watermark = None
    plan = SubagentContextFactory(
        source=AgentSessionHistorySource(
            manager, blobs, error_type=error_type, detach_message=detach_message
        ),
        mapper=lambda value: (value,),
    ).build(
        tier=choice.tier,
        watermark=TranscriptWatermark(watermark) if watermark else None,
        system_prompt=system_prompt,
        allowed_tools=allowed_tools,
    )
    return plan, watermark


__all__ = [
    "AgentSessionHistorySource",
    "build_agent_context_plan",
    "AgentInputActivity",
    "AgentInputActivityPort",
    "AgentInputFacade",
    "AgentInputWaitOutcome",
    "NoticeWakePolicy",
    "RootAgentInput",
    "SessionMultiAgentRuntime",
    "SessionSubagentDriver",
    "SessionSubagentBinding",
    "SessionSubagentFactory",
    "SessionSubagentCreationError",
    "SessionSubagentRequest",
    "SessionTreeCloseResult",
    "agent_input_application_message",
    "bind_agent_session_multiagent",
    "build_agent_session_input_facade",
    "completion_notice_to_message",
    "compose_multiagent_before_release",
    "install_agent_forked_history",
    "project_agent_round_result",
    "standard_completion_notice_text",
]
