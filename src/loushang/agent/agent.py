from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable, Mapping
from contextlib import nullcontext
from dataclasses import replace
from typing import Any, cast

from loushang.agent.agent_loop import run_agent_loop, run_agent_loop_continue
from loushang.agent.model_transport import (
    is_prepared_request_conformant,
    is_synthetic_model_transport,
    prepared_request_conformant,
)
from loushang.agent.pending_work import PendingWork
from loushang.agent.types import (
    AfterToolCallContext,
    AfterToolCallResult,
    AgentContext,
    AgentEvent,
    AgentLoopConfig,
    AgentMessage,
    AgentOptions,
    AgentRunOptions,
    AgentState,
    AgentThinkingBudgetMap,
    AgentTool,
    BeforeToolCallContext,
    BeforeToolCallResult,
    StreamFn,
    ThinkingLevel,
    ToolExecutionMode,
    ToolRun,
)
from loushang.ai.api import stream
from loushang.ai.errors import AIError, AIErrorCode, AIErrorInfo
from loushang.ai.messages import canonicalize_user_message
from loushang.ai.model import Capabilities, Model
from loushang.ai.model.registry import resolve_model_api
from loushang.ai.options import CallOptions, ReasoningOptions, RetryOptions
from loushang.ai.types import (
    AssistantMessage,
    ImagePart,
    Message,
    TextPart,
    ToolResultMessage,
    Usage,
    UserMessage,
)
from loushang.foundation.json import JSONValue

_ABORT_EXECUTION_CANCEL_DELAY_S = 0.05


def _public_run_failure_message(error: Exception, *, aborted: bool) -> str:
    if aborted:
        return "Request aborted by user"
    if isinstance(error, AIError):
        return error.info.message
    return "Agent run failed."


def _run_failure_error_info(
    error: Exception,
    *,
    aborted: bool,
    model: Model,
) -> dict[str, JSONValue]:
    if aborted:
        return AIErrorInfo(
            code=AIErrorCode.CANCELLED,
            message=_public_run_failure_message(error, aborted=True),
            source="loushang.agent",
            retryable=False,
            provider=model.provider_id,
            endpoint=model.endpoint_id,
            model=model.id,
            details={"exceptionType": error.__class__.__name__},
        ).to_dict()
    if isinstance(error, AIError):
        return error.info.to_dict()
    message = _public_run_failure_message(error, aborted=aborted)
    return AIErrorInfo(
        code=AIErrorCode.CANCELLED if aborted else AIErrorCode.STREAM,
        message=message,
        source="loushang.agent",
        retryable=False,
        provider=model.provider_id,
        endpoint=model.endpoint_id,
        model=model.id,
        details={"exceptionType": error.__class__.__name__},
    ).to_dict()


class AgentStateError(RuntimeError):
    """Agent 状态错误，当操作在非法状态下执行时抛出。"""

    pass


@prepared_request_conformant
async def _default_stream(model, context, options=None):
    return await stream(model, context, options)


def _default_model() -> Model:
    return Model(
        id="unknown",
        name="unknown",
        provider="unknown",
        endpoint="unknown",
        capabilities=Capabilities(
            reasoning=False,
            input=("text",),
            context_window=None,
            max_tokens=None,
        ),
    )


def _default_convert_to_llm(messages: list[AgentMessage]) -> list[Message]:
    result: list[Message] = []
    for message in messages:
        if (
            isinstance(message, UserMessage | AssistantMessage | ToolResultMessage)
            or getattr(message, "role", None) == "toolResult"
        ):
            result.append(cast(Message, message))
    return result


class AbortSignal:
    def __init__(self) -> None:
        self.pending_work: PendingWork | None = None
        self.aborted = False
        self._execution_tasks: set[asyncio.Task[Any]] = set()

    @property
    def default_tool_timeout(self) -> float | None:
        return self.pending_work.default_timeout if self.pending_work is not None else None

    def _register_execution_task(self, task: asyncio.Task[Any]) -> None:
        self._execution_tasks.add(task)
        task.add_done_callback(self._execution_tasks.discard)
        if self.aborted and not task.done():
            task.cancel()

    def _unregister_execution_task(self, task: asyncio.Task[Any]) -> None:
        self._execution_tasks.discard(task)

    def _cancel_execution_tasks(self) -> None:
        for task in tuple(self._execution_tasks):
            if not task.done():
                task.cancel()


class AbortController:
    def __init__(self) -> None:
        self.signal = AbortSignal()
        self._force_cancel_handle: asyncio.TimerHandle | None = None

    def abort(self) -> None:
        if self.signal.aborted:
            return
        self.signal.aborted = True
        if self.signal.pending_work is not None:
            self.signal.pending_work.wake()
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self.signal._cancel_execution_tasks()
            return
        self._force_cancel_handle = loop.call_later(
            _ABORT_EXECUTION_CANCEL_DELAY_S,
            self.signal._cancel_execution_tasks,
        )

    def finish(self) -> None:
        if self._force_cancel_handle is not None:
            self._force_cancel_handle.cancel()
            self._force_cancel_handle = None


class PendingMessageQueue:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self._messages: list[AgentMessage] = []

    def enqueue(self, message: AgentMessage) -> None:
        self._messages.append(message)

    def has_items(self) -> bool:
        return bool(self._messages)

    def drain(self) -> list[AgentMessage]:
        if self.mode == "all":
            drained = list(self._messages)
            self._messages.clear()
            return drained
        if not self._messages:
            return []
        return [self._messages.pop(0)]

    def matches(self, identities: tuple[int, ...]) -> bool:
        """Check the exact pending objects, including repeated messages with equal text."""
        return tuple(map(id, self._messages)) == identities

    def clear(self) -> None:
        self._messages.clear()


class Agent:
    def __init__(self, **kwargs: Any) -> None:
        options = AgentOptions(**kwargs)
        self._state = _create_agent_state(options.initial_state)
        self.convert_to_llm = options.convert_to_llm or _default_convert_to_llm
        self._deferred_tool_timeout = options.deferred_tool_timeout
        self._deferred_tool_results = options.deferred_tool_results and options.convert_to_llm is not None
        self.transform_context = options.transform_context
        self.stream_fn = options.stream_fn or _default_stream
        self.model_transport_requires_prepared_request_conformance = False
        self.call_options = options.call_options or CallOptions()
        self.prepare_model_call = options.prepare_model_call
        self.before_tool_call = options.before_tool_call
        self.after_tool_call = options.after_tool_call
        self.mailbox_queue = PendingMessageQueue("all")
        self.steering_queue = PendingMessageQueue(options.steering_mode)
        self.follow_up_queue = PendingMessageQueue(options.follow_up_mode)
        self._session_id = options.session_id
        self._thinking_budgets = options.thinking_budgets
        self._max_retry_delay_ms = options.max_retry_delay_ms
        self.tool_execution = options.tool_execution
        self._listeners: dict[
            Callable[[AgentEvent, AbortSignal], Awaitable[None] | None], None
        ] = {}
        self._active_run_task: asyncio.Task[None] | None = None
        self._active_abort_controller: AbortController | None = None

    @property
    def state(self) -> AgentState:
        return self._state

    @property
    def signal(self) -> AbortSignal | None:
        if self._active_abort_controller is None:
            return None
        return self._active_abort_controller.signal

    # === Runtime state setters (aligned with pi-agent) ===

    @property
    def system_prompt(self) -> str:
        """Get the current system prompt."""
        return self._state.system_prompt

    @system_prompt.setter
    def system_prompt(self, value: str) -> None:
        """Set the system prompt."""
        self._state.system_prompt = value

    @property
    def model(self) -> Model:
        """Get the current model."""
        return self._state.model

    @model.setter
    def model(self, value: Model) -> None:
        """Set the model for subsequent calls."""
        self._state.model = value

    @property
    def thinking_level(self) -> ThinkingLevel | None:
        """Get the current thinking/reasoning level."""
        return self._state.thinking_level

    @thinking_level.setter
    def thinking_level(self, value: ThinkingLevel | None) -> None:
        """Set the thinking/reasoning level."""
        self._state.thinking_level = value

    @property
    def tools(self) -> list[AgentTool[Any]]:
        """Get a copy of the current tools list."""
        return list(self._state.tools)

    @tools.setter
    def tools(self, value: list[AgentTool[Any]]) -> None:
        """Set the tools list."""
        self._state.set_tools(value)

    def get_effective_call_options(self) -> CallOptions:
        """Return the options that the next model call will actually receive."""

        return replace(
            self.call_options,
            cache_key=self.call_options.cache_key or self.session_id,
            reasoning=self.call_options.reasoning
            or _reasoning_options(
                self._state.thinking_level,
                cast(Mapping[str, int] | None, self.thinking_budgets),
            ),
            retry=self.call_options.retry or _retry_options(self.max_retry_delay_ms),
        )

    @property
    def tool_execution(self) -> ToolExecutionMode:
        """Get the tool execution mode (sequential or parallel)."""
        return self._tool_execution

    @tool_execution.setter
    def tool_execution(self, value: ToolExecutionMode) -> None:
        """Set the tool execution mode."""
        self._tool_execution = value

    @property
    def before_tool_call(
        self,
    ) -> (
        Callable[
            [BeforeToolCallContext, object | None],
            Awaitable[BeforeToolCallResult | None],
        ]
        | None
    ):
        """Get the beforeToolCall hook if set."""
        return self._before_tool_call

    @before_tool_call.setter
    def before_tool_call(
        self,
        value: Callable[
            [BeforeToolCallContext, object | None],
            Awaitable[BeforeToolCallResult | None],
        ]
        | None,
    ) -> None:
        """Set the beforeToolCall hook called before each tool execution."""
        self._before_tool_call = value

    @property
    def after_tool_call(
        self,
    ) -> (
        Callable[
            [AfterToolCallContext, object | None], Awaitable[AfterToolCallResult | None]
        ]
        | None
    ):
        """Get the afterToolCall hook if set."""
        return self._after_tool_call

    @after_tool_call.setter
    def after_tool_call(
        self,
        value: Callable[
            [AfterToolCallContext, object | None], Awaitable[AfterToolCallResult | None]
        ]
        | None,
    ) -> None:
        """Set the afterToolCall hook called after each tool execution."""
        self._after_tool_call = value

    # === Stream/advanced options (aligned with pi-agent) ===

    @property
    def session_id(self) -> str | None:
        """Get the current session ID used for provider caching."""
        return self._session_id

    @session_id.setter
    def session_id(self, value: str | None) -> None:
        """Set the session ID for provider caching.

        Call this when switching sessions (new session, branch, resume).
        """
        self._session_id = value

    @property
    def thinking_budgets(self) -> AgentThinkingBudgetMap | None:
        """Get custom token budgets for thinking levels (token-based providers only)."""
        return self._thinking_budgets

    @thinking_budgets.setter
    def thinking_budgets(self, value: AgentThinkingBudgetMap | None) -> None:
        """Set custom thinking budgets for token-based providers."""
        self._thinking_budgets = value

    @property
    def max_retry_delay_ms(self) -> int | None:
        """Get the maximum delay in milliseconds to wait for a server-requested retry."""
        return self._max_retry_delay_ms

    @max_retry_delay_ms.setter
    def max_retry_delay_ms(self, value: int | None) -> None:
        """Set the maximum delay to wait for server-requested retries.

        If the server's requested delay exceeds this value, the request fails immediately,
        allowing higher-level retry logic to handle it with user visibility.
        Set to 0 to disable the cap.
        """
        self._max_retry_delay_ms = value

    # === Convenience properties ===

    @property
    def model_transport_is_prepared_request_conformant(self) -> bool:
        """Report conformance for the currently installed transport."""

        return (
            self.stream_fn is _default_stream
            or self.stream_fn is stream
            or is_prepared_request_conformant(self.stream_fn)
        )

    @property
    def model_transport_is_explicitly_synthetic(self) -> bool:
        """Report the current transport's visible test/simulation opt-out."""

        return is_synthetic_model_transport(self.stream_fn)

    @property
    def is_streaming(self) -> bool:
        """Check if the agent is currently processing a prompt."""
        return self._state.is_streaming

    @property
    def messages(self) -> list[AgentMessage]:
        """Get a copy of the conversation messages."""
        return list(self._state.messages)

    @property
    def error_message(self) -> str | None:
        """Get the last error message if any."""
        return self._state.error_message

    # === Message manipulation methods (aligned with pi-agent) ===

    def replace_messages(self, messages: list[AgentMessage]) -> None:
        """Replace all messages in the conversation.

        Equivalent to pi-agent's replaceMessages().

        Whole-list replacement must use `AgentState.set_messages()` to preserve
        top-level copy semantics. Incremental updates should mutate the live
        list returned by `state.messages`.
        """
        self._state.set_messages(
            [cast(AgentMessage, canonicalize_user_message(m)) for m in messages]
        )

    def append_message(self, message: AgentMessage) -> None:
        """Append a single message to the conversation.

        Equivalent to pi-agent's appendMessage().
        """
        self._state.messages.append(cast(AgentMessage, canonicalize_user_message(message)))

    def clear_messages(self) -> None:
        """Clear all messages from the conversation.

        Equivalent to pi-agent's clearMessages().

        This is an intentional in-place mutation of the live messages list,
        rather than a whole-list replacement.
        """
        self._state.messages.clear()

    @property
    def steering_mode(self) -> str:
        return self.steering_queue.mode

    @steering_mode.setter
    def steering_mode(self, mode: str) -> None:
        self.steering_queue.mode = mode

    @property
    def follow_up_mode(self) -> str:
        return self.follow_up_queue.mode

    @follow_up_mode.setter
    def follow_up_mode(self, mode: str) -> None:
        self.follow_up_queue.mode = mode

    def subscribe(
        self, listener: Callable[[AgentEvent, AbortSignal], Awaitable[None] | None]
    ) -> Callable[[], None]:
        self._listeners.setdefault(listener, None)

        def unsubscribe() -> None:
            self._listeners.pop(listener, None)

        return unsubscribe

    def _wake_pending_work(self) -> None:
        controller = self._active_abort_controller
        if controller is not None and controller.signal.pending_work is not None:
            controller.signal.pending_work.wake()

    def steer(self, message: AgentMessage) -> AgentMessage:
        queued_message = cast(AgentMessage, canonicalize_user_message(message))
        self.steering_queue.enqueue(queued_message)
        self._wake_pending_work()
        return queued_message

    def follow_up(self, message: AgentMessage) -> AgentMessage:
        queued_message = cast(AgentMessage, canonicalize_user_message(message))
        self.follow_up_queue.enqueue(queued_message)
        return queued_message

    def enqueue_mailbox(self, message: AgentMessage) -> AgentMessage:
        """Queue system-owned input outside the editable user queues."""

        queued_message = cast(AgentMessage, canonicalize_user_message(message))
        self.mailbox_queue.enqueue(queued_message)
        self._wake_pending_work()
        return queued_message

    def clear_mailbox_queue(self) -> None:
        self.mailbox_queue.clear()

    def clear_steering_queue(self) -> None:
        self.steering_queue.clear()

    def clear_follow_up_queue(self) -> None:
        self.follow_up_queue.clear()

    def take_user_input(self, steering: tuple[int, ...], follow_up: tuple[int, ...]) -> bool:
        """Withdraw only undelivered user input on the owning loop, preserving mailbox work."""
        if not self.steering_queue.matches(steering) or not self.follow_up_queue.matches(follow_up):
            return False
        self.clear_steering_queue()
        self.clear_follow_up_queue()
        return True

    def clear_all_queues(self) -> None:
        self.clear_mailbox_queue()
        self.clear_steering_queue()
        self.clear_follow_up_queue()

    def has_queued_messages(self) -> bool:
        return (
            self.mailbox_queue.has_items()
            or self.steering_queue.has_items()
            or self.follow_up_queue.has_items()
        )

    def abort(self) -> None:
        if self._active_abort_controller is not None:
            self._active_abort_controller.abort()

    async def wait_for_idle(self) -> None:
        active_task = self._active_run_task
        if active_task is not None:
            await asyncio.shield(active_task)

    def reset(self) -> None:
        self._state.set_messages([])
        self._state.is_streaming = False
        self._state.streaming_message = None
        self._state.pending_tool_calls = set()
        self._state.error_message = None
        self.clear_all_queues()

    async def prompt(
        self,
        input: str | AgentMessage | list[AgentMessage],
        images: list[ImagePart] | None = None,
        *,
        model_call_purpose: str = "main",
        run_options: AgentRunOptions | None = None,
    ) -> None:
        if self._active_run_task is not None:
            raise AgentStateError(
                "Agent is already processing a prompt. Use steer() or followUp() to queue messages, or wait for completion."
            )
        messages = self._normalize_prompt_input(input, images)
        await self._run_prompt_messages(
            messages,
            model_call_purpose=model_call_purpose,
            run_options=run_options,
        )

    async def continue_run(
        self,
        *,
        model_call_purpose: str = "continuation",
        run_options: AgentRunOptions | None = None,
    ) -> None:
        if self._active_run_task is not None:
            raise AgentStateError(
                "Agent is already processing. Wait for completion before continuing."
            )

        last_message = self._state.messages[-1] if self._state.messages else None
        if last_message is None:
            raise RuntimeError("No messages to continue from")

        if getattr(last_message, "role", None) == "assistant":
            if (run_options is None or run_options.deliver_queued_input) and self.mailbox_queue.has_items():
                await self._run_prompt_messages(
                    [],
                    take_queued_input=self.mailbox_queue.drain,
                    model_call_purpose=model_call_purpose,
                    run_options=run_options,
                )
                return

            if (run_options is None or run_options.deliver_queued_input) and self.steering_queue.has_items():
                await self._run_prompt_messages(
                    [],
                    take_queued_input=self.steering_queue.drain,
                    skip_initial_steering_poll=True,
                    model_call_purpose=model_call_purpose,
                    run_options=run_options,
                )
                return

            if (run_options is None or run_options.deliver_queued_input) and self.follow_up_queue.has_items():
                await self._run_prompt_messages(
                    [],
                    take_queued_input=self.follow_up_queue.drain,
                    model_call_purpose=model_call_purpose,
                    run_options=run_options,
                )
                return

            if getattr(last_message, "stop_reason", None) == "error":
                await self._run_continuation(
                    model_call_purpose=model_call_purpose,
                    drop_terminal_error=True,
                    run_options=run_options,
                )
                return

            raise RuntimeError("Cannot continue from message role: assistant")

        await self._run_continuation(model_call_purpose=model_call_purpose, run_options=run_options)

    async def _run_prompt_messages(
        self,
        messages: list[AgentMessage],
        skip_initial_steering_poll: bool = False,
        *,
        model_call_purpose: str = "main",
        run_options: AgentRunOptions | None = None,
        take_queued_input: Callable[[], list[AgentMessage]] | None = None,
    ) -> None:
        if run_options is not None and not isinstance(run_options, AgentRunOptions):
            raise TypeError("Agent invocation requires AgentRunOptions")

        async def executor(signal: AbortSignal) -> None:
            if run_options is not None and run_options.checkpoint is not None:
                run_options.checkpoint()
            pending = list(messages)
            context = self._create_context_snapshot(run_options=run_options)
            config = self._create_loop_config(
                skip_initial_steering_poll=skip_initial_steering_poll,
                run_options=run_options,
            )
            selected_stream = self._invocation_stream(run_options)
            # Consume the original queue only after admission and invocation
            # setup succeed. A clear during scope entry must remain effective.
            if take_queued_input is not None:
                pending = take_queued_input()
                if not pending:
                    return
            await run_agent_loop(
                pending,
                context,
                config,
                self._process_event,
                signal=signal,
                stream_fn=selected_stream,
                model_call_purpose=model_call_purpose,
            )

        await self._run_with_lifecycle(executor, run_options=run_options)

    async def _run_continuation(
        self,
        *,
        model_call_purpose: str = "continuation",
        drop_terminal_error: bool = False,
        run_options: AgentRunOptions | None = None,
    ) -> None:
        async def executor(signal: AbortSignal) -> None:
            context = self._create_context_snapshot(run_options=run_options)
            if drop_terminal_error:
                last_message = context.messages[-1] if context.messages else None
                if (
                    isinstance(last_message, AssistantMessage)
                    and last_message.stop_reason == "error"
                ):
                    context.messages.pop()
            await run_agent_loop_continue(
                context,
                self._create_loop_config(run_options=run_options),
                self._process_event,
                signal=signal,
                stream_fn=self._invocation_stream(run_options),
                model_call_purpose=model_call_purpose,
            )

        await self._run_with_lifecycle(executor, run_options=run_options)

    def _invocation_stream(self, run_options: AgentRunOptions | None) -> StreamFn:
        selected = (
            run_options.stream_fn
            if run_options is not None and run_options.stream_fn is not None
            else self.stream_fn
        )
        if (
            run_options is not None and run_options.stream_fn is not None
            and self.prepare_model_call is not None
            and selected is not stream
            and not is_prepared_request_conformant(selected)
            and not is_synthetic_model_transport(selected)
        ):
            raise ValueError(
                "invocation transport requires its own prepared-request or synthetic declaration"
            )
        return selected

    def _create_context_snapshot(self, *, run_options: AgentRunOptions | None = None) -> AgentContext:
        return AgentContext(
            system_prompt=(
                None
                if self._state.provider_window is not None
                else run_options.system_prompt if run_options is not None and run_options.system_prompt is not None
                else self._state.system_prompt
            ),
            messages=[
                cast(AgentMessage, canonicalize_user_message(message))
                for message in self._state.messages
            ],
            tools=[tool for tool in self._state.tools if (
                run_options is None or run_options.tool_names is None or tool.name in run_options.tool_names
            )],
            provider_window=self._state.provider_window,
        )

    def _create_loop_config(
        self, *, skip_initial_steering_poll: bool = False,
        run_options: AgentRunOptions | None = None,
    ) -> AgentLoopConfig:
        local_skip = skip_initial_steering_poll

        async def get_mailbox_messages() -> list[AgentMessage]:
            if run_options is not None and not run_options.deliver_queued_input:
                return []
            return self.mailbox_queue.drain()

        async def get_steering_messages() -> list[AgentMessage]:
            nonlocal local_skip
            if run_options is not None and not run_options.deliver_queued_input:
                return []
            if local_skip:
                local_skip = False
                return []
            return self.steering_queue.drain()

        async def get_follow_up_messages() -> list[AgentMessage]:
            if run_options is not None and not run_options.deliver_queued_input:
                return []
            return self.follow_up_queue.drain()

        call_options = self.get_effective_call_options()
        return AgentLoopConfig(
            model=self._state.model,
            call_options=call_options,
            tool_execution=self.tool_execution,
            before_tool_call=self.before_tool_call,
            after_tool_call=self.after_tool_call,
            prepare_model_call=self.prepare_model_call,
            require_prepared_request_conformance=(
                self.model_transport_requires_prepared_request_conformance
            ),
            convert_to_llm=self.convert_to_llm,
            transform_context=self.transform_context,
            get_mailbox_messages=get_mailbox_messages,
            tool_run=ToolRun(
                self.steering_queue.has_items
                if run_options is None or run_options.deliver_queued_input
                else lambda: False
            ),
            get_steering_messages=get_steering_messages,
            get_follow_up_messages=get_follow_up_messages,
            execution_scope=run_options.execution_scope if run_options is not None else None,
            checkpoint=run_options.checkpoint if run_options is not None else None,
        )

    def _normalize_prompt_input(
        self,
        input: str | AgentMessage | list[AgentMessage],
        images: list[ImagePart] | None = None,
    ) -> list[AgentMessage]:
        if isinstance(input, list):
            return [
                cast(AgentMessage, canonicalize_user_message(message))
                for message in input
            ]
        if not isinstance(input, str):
            return [cast(AgentMessage, canonicalize_user_message(input))]
        content: list[TextPart | ImagePart] = [TextPart(type="text", text=input)]
        if images:
            content.extend(images)
        return [UserMessage(role="user", content=content, timestamp=time.time() * 1000)]

    async def _run_with_lifecycle(
        self, executor: Callable[[AbortSignal], Awaitable[None]], *,
        run_options: AgentRunOptions | None = None,
    ) -> None:
        if self._active_run_task is not None:
            raise AgentStateError("Agent is already processing.")

        scope = (
            run_options.execution_scope()
            if run_options is not None and run_options.execution_scope is not None
            else nullcontext()
        )

        abort_controller = AbortController()
        if self._deferred_tool_results and (run_options is None or run_options.deliver_queued_input):
            abort_controller.signal.pending_work = PendingWork(self._deferred_tool_timeout)
        self._active_abort_controller = abort_controller
        self._state.is_streaming = True
        self._state.streaming_message = None
        self._state.error_message = None

        async def runner() -> None:
            async def execute() -> None:
                try:
                    await executor(abort_controller.signal)
                except asyncio.CancelledError:
                    if not abort_controller.signal.aborted:
                        raise
                    await self._handle_run_failure(
                        RuntimeError("Request aborted by user"), aborted=True
                    )
                except Exception as error:
                    await self._handle_run_failure(
                        error, aborted=abort_controller.signal.aborted
                    )

            entered = False
            try:
                with scope:
                    entered = True
                    try:
                        await execute()
                    finally:
                        work = abort_controller.signal.pending_work
                        if work is not None:
                            await work.close()
            except Exception as error:
                if entered:
                    raise
                # Failed publication still produces the original failure event,
                # but no execution authority was acquired by this task.
                await self._handle_run_failure(
                    error, aborted=abort_controller.signal.aborted
                )
            finally:
                self._finish_run()

        self._active_run_task = asyncio.create_task(runner())
        active_task = self._active_run_task
        caller_cancelled = False
        while not active_task.done():
            try:
                await asyncio.shield(active_task)
            except asyncio.CancelledError:
                caller_cancelled = True
                abort_controller.abort()
        active_task.result()
        if caller_cancelled:
            raise asyncio.CancelledError

    async def _handle_run_failure(self, error: Exception, *, aborted: bool) -> None:
        error_message = _public_run_failure_message(error, aborted=aborted)
        error_info = _run_failure_error_info(
            error,
            aborted=aborted,
            model=self._state.model,
        )
        failure_message = AssistantMessage(
            role="assistant",
            content=[TextPart(type="text", text="")],
            api=_resolve_failure_message_api(self._state.model),
            provider=self._state.model.provider_id,
            endpoint=self._state.model.endpoint_id,
            model=self._state.model.id,
            response_id=None,
            usage=_empty_usage(),
            stop_reason="aborted" if aborted else "error",
            error_message=error_message,
            timestamp=time.time() * 1000,
            error_info=error_info,
        )
        self._state.messages.append(failure_message)
        self._state.error_message = failure_message.error_message
        await self._process_event({"type": "agent_end", "messages": [failure_message]})

    def _finish_run(self) -> None:
        self._state.is_streaming = False
        self._state.streaming_message = None
        self._state.pending_tool_calls = set()
        if self._active_abort_controller is not None:
            self._active_abort_controller.finish()
        self._active_abort_controller = None
        self._active_run_task = None

    async def _process_event(self, event: AgentEvent) -> None:
        if event["type"] == "message_start" or event["type"] == "message_update":
            self._state.streaming_message = event["message"]
        elif event["type"] == "message_end":
            self._state.streaming_message = None
            self._state.messages.append(event["message"])
        elif event["type"] == "tool_execution_start":
            self._state.pending_tool_calls = set(self._state.pending_tool_calls)
            self._state.pending_tool_calls.add(event["tool_call_id"])
        elif event["type"] == "tool_execution_end":
            self._state.pending_tool_calls = set(self._state.pending_tool_calls)
            self._state.pending_tool_calls.discard(event["tool_call_id"])
        elif event["type"] == "turn_end":
            message = event["message"]
            if isinstance(message, AssistantMessage) and message.error_message:
                self._state.error_message = message.error_message
        elif event["type"] == "agent_end":
            self._state.streaming_message = None

        if self._active_abort_controller is None:
            raise RuntimeError("Agent listener invoked outside active run")
        signal = self._active_abort_controller.signal
        for listener in list(self._listeners):
            result = listener(event, signal)
            if asyncio.iscoroutine(result):
                await result


def _initial_state_value(
    initial_state: AgentState | Mapping[str, Any] | object, key: str, default: Any
) -> Any:
    if isinstance(initial_state, Mapping):
        return initial_state.get(key, default)
    return getattr(initial_state, key, default)


def _create_agent_state(
    initial_state: AgentState | Mapping[str, Any] | object | None,
) -> AgentState:
    if initial_state is None:
        return AgentState(
            system_prompt="", model=_default_model(), thinking_level=None
        )

    return AgentState(
        system_prompt=_initial_state_value(initial_state, "system_prompt", ""),
        model=_initial_state_value(initial_state, "model", _default_model()),
        thinking_level=_initial_state_value(initial_state, "thinking_level", None),
        tools=_initial_state_value(initial_state, "tools", []),
        messages=_initial_state_value(initial_state, "messages", []),
        is_streaming=_initial_state_value(initial_state, "is_streaming", False),
        streaming_message=_initial_state_value(
            initial_state, "streaming_message", None
        ),
        pending_tool_calls=set(
            _initial_state_value(initial_state, "pending_tool_calls", set())
        ),
        error_message=_initial_state_value(initial_state, "error_message", None),
    )


def _reasoning_options(
    thinking_level: ThinkingLevel | None,
    thinking_budgets: Mapping[str, int] | None,
) -> ReasoningOptions | None:
    if thinking_level is None:
        return None
    if thinking_level == "off":
        return ReasoningOptions(enabled=False)
    budget_tokens = None
    if thinking_budgets is not None:
        budget = thinking_budgets.get(thinking_level)
        if isinstance(budget, int):
            budget_tokens = budget
    return ReasoningOptions(
        enabled=True,
        effort=thinking_level,
        budget_tokens=budget_tokens,
    )


def _retry_options(max_retry_delay_ms: int | None) -> RetryOptions | None:
    if not isinstance(max_retry_delay_ms, int):
        return None
    return RetryOptions(
        max_attempts=1, max_delay_seconds=max(0, max_retry_delay_ms) / 1000
    )


def _empty_usage() -> Usage:
    return Usage(
        input=0,
        output=0,
        cache_read=0,
        cache_write=0,
        total_tokens=0,
        cost=None,
    )


def _resolve_failure_message_api(model: Model) -> str:
    try:
        return resolve_model_api(model)
    except ValueError:
        return model.endpoint_id


__all__ = [
    "Agent",
    "AbortController",
    "AbortSignal",
    "PendingMessageQueue",
    "AgentStateError",
]
