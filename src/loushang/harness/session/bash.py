"""Standard Bash execution binding for composed Agent sessions.

Products provide the selected Bash definition, transcript append callback, and
optional extension hook.  This module owns the Bash-specific parameter shape,
operation binding, streaming, abort, result normalization, and transcript
recording.  Historical command-execution names remain compatibility aliases.
"""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol, cast

from loushang.agent import AbortController
from loushang.agent.types import AgentToolResult, TextPart
from loushang.harness.artifacts import SessionBlobRef
from loushang.harness.conversation import CommandExecutionRecord
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.protocol import artifact_cleanup_diagnostic
from loushang.harness.workspace.exec import ExecOutputChunk

if TYPE_CHECKING:
    from loushang.harness.artifacts import SessionBlobStore

CommandOutputCallback = Callable[[ExecOutputChunk], Awaitable[None] | None]
AppendCommandRecord = Callable[[CommandExecutionRecord], Awaitable[object]]
ContextRefresher = Callable[[], None]
CommandDefinitionProvider = Callable[[], ToolDefinition | None]
CommandCallIdFactory = Callable[[], str]
CommandParametersBuilder = Callable[[str, str], Mapping[str, object]]


class _BashResultSession(Protocol):
    async def execute_bash(self, command: str, **options: object) -> dict[str, object]: ...


async def _execute_bash_with_complete_error(
    session: _BashResultSession, command: str, options: Mapping[str, object]
) -> dict[str, object]:
    """Recover a nonzero result whose preview matches reported complete byte counts."""
    preview = ""

    def observe(chunk):
        nonlocal preview
        # The original SDK forwards cumulative tool previews, not raw
        # byte deltas. Never concatenate them or parse exception text.
        preview = chunk.text

    try:
        result = await session.execute_bash(
            command,
            **dict(options),
            **({"on_output": observe} if options else {}),
        )
    except RuntimeError as error:
        details = getattr(error, "tool_result_details", None)
        if not options or not isinstance(details, Mapping):
            raise
        counts = [
            details.get("stdout_total_bytes"),
            details.get("stderr_total_bytes"),
        ]
        if (
            type(details.get("exit_code")) is not int
            or details["exit_code"] == 0
            or details.get("timed_out") is not False
            or details.get("cancelled") is not False
            or details.get("truncated") is not False
            or details.get("stdio_complete") is not True
            or details.get("stdio_drain_reason") is not None
            or details.get("artifact_retention_error") is not None
            or any(type(n) is not int or n < 0 for n in counts)
            or sum(cast(list[int], counts)) != len(preview.encode("utf-8"))
        ):
            raise
        result = bash_result_from_tool_result(
            AgentToolResult(
                content=[TextPart(type="text", text=preview)],
                details=dict(details),
            )
        )
    return result



class CommandToolExecutor(Protocol):
    """Exact tool-host operation consumed by Bash execution."""

    def __call__(
        self,
        definition: ToolDefinition,
        *,
        tool_call_id: str,
        arguments: dict[str, object],
        signal: object | None = None,
        on_update: Callable[[object], Awaitable[None]] | None = None,
        operation_bindings: Mapping[str, object] | None = None,
    ) -> Awaitable[object]: ...


@dataclass(frozen=True)
class UserBashRequest:
    command: str
    cwd: str
    exclude_from_context: bool


@dataclass(frozen=True)
class UserBashHookResult:
    """Optional intercepted result or execution operations for a Bash command."""

    result: Mapping[str, object] | None = None
    operations: object | None = None


BashCommandHook = Callable[[UserBashRequest], Awaitable[UserBashHookResult | None]]


class _OutputObserver:
    """Keep at most one in-flight callback and the newest cumulative preview."""

    def __init__(self, callback: CommandOutputCallback | None) -> None:
        self.callback = callback
        self.latest: ExecOutputChunk | None = None
        self.task: asyncio.Task[None] | None = None

    def publish(self, chunk: ExecOutputChunk) -> None:
        if self.callback is None:
            return
        if self.task is not None:
            if not self.task.done():
                self.latest = chunk
                return
            self.task.result()
        forwarded = self.callback(chunk)
        if inspect.isawaitable(forwarded):
            self.task = asyncio.create_task(self._deliver(forwarded))

    async def _deliver(self, forwarded: Awaitable[None]) -> None:
        await forwarded
        while self.latest is not None and self.callback is not None:
            chunk, self.latest = self.latest, None
            update = self.callback(chunk)
            if inspect.isawaitable(update):
                await update

    async def close(self) -> None:
        if self.task is None:
            return
        try:
            done, _ = await asyncio.wait((self.task,), timeout=0.1)
            if done:
                self.task.result()
        finally:
            if not self.task.done():
                self.task.cancel()
                await asyncio.gather(self.task, return_exceptions=True)


@dataclass
class BashCommandExecutionRuntime:
    """Run one Bash tool at a time and commit its result to the transcript."""

    command_name: str
    get_cwd: Callable[[], str]
    get_definition: CommandDefinitionProvider
    build_execution_params: CommandParametersBuilder
    create_call_id: CommandCallIdFactory
    execute_definition: CommandToolExecutor
    append_record: AppendCommandRecord
    refresh_context: ContextRefresher
    before_execute: BashCommandHook | None = None
    operations: object | None = None
    _abort_controller: AbortController | None = field(default=None, init=False)
    _completion: asyncio.Future[BaseException | None] | None = field(default=None, init=False)

    @property
    def is_running(self) -> bool:
        return self._abort_controller is not None

    async def execute(
        self,
        command: str,
        *,
        cwd: str | None = None,
        env: list[list[str] | tuple[str, str]]
        | tuple[tuple[str, str], ...]
        | None = None,
        timeout_seconds: float | None = None,
        stdin: str | None = None,
        exclude_from_context: bool = False,
        on_output: CommandOutputCallback | None = None,
        operations: object | None = None,
    ) -> dict[str, object]:
        if self._abort_controller is not None:
            raise RuntimeError(f"{self.command_name} execution already in progress")

        controller = AbortController()
        self._abort_controller = controller
        completion = self._completion = asyncio.get_running_loop().create_future()
        failure: BaseException | None = None
        preview = ""
        observer = _OutputObserver(on_output)
        try:
            effective_cwd = cwd or self.get_cwd()
            selected_operations = (
                operations if operations is not None else self.operations
            )
            if self.before_execute is not None:
                interception = await self.before_execute(
                    UserBashRequest(
                        command=command,
                        cwd=effective_cwd,
                        exclude_from_context=exclude_from_context,
                    )
                )
                if interception is not None:
                    if interception.result is not None:
                        result = dict(interception.result)
                        await self.record_result(
                            command=command,
                            result=result,
                            exclude_from_context=exclude_from_context,
                        )
                        return result
                    if interception.operations is not None:
                        selected_operations = interception.operations

            definition = self.get_definition()
            if definition is None:
                raise RuntimeError(f"{self.command_name} tool is not registered")

            async def forward_update(partial_result: object) -> None:
                nonlocal preview
                details = getattr(partial_result, "details", None)
                stream = details.get("stream") if isinstance(details, dict) else None
                if stream not in {"stdout", "stderr"}:
                    return
                text = "".join(
                    block.text
                    for block in getattr(partial_result, "content", ())
                    if getattr(block, "type", None) == "text"
                    and isinstance(getattr(block, "text", None), str)
                )
                if not text:
                    return
                # Built-in commands publish cumulative previews. Older adapters
                # supply individual deltas and expect them in arrival order.
                chunk = ExecOutputChunk(stream=stream, text=text)
                if isinstance(details, Mapping) and details.get("cumulative") is True:
                    preview = text
                    observer.publish(chunk)
                else:
                    preview = (preview + text)[-65536:]
                    if on_output is not None:
                        forwarded = on_output(chunk)
                        if inspect.isawaitable(forwarded):
                            await forwarded

            params: dict[str, object] = (
                {"command": command, "cwd": effective_cwd}
                if getattr(definition, "name", None) == "shell"
                else dict(self.build_execution_params(command, effective_cwd))
            )
            if env is not None:
                params["env"] = [list(pair) for pair in env]
            if timeout_seconds is not None:
                params["timeout_seconds"] = timeout_seconds
            if stdin is not None:
                params["stdin"] = stdin
            try:
                try:
                    tool_result = await self.execute_definition(
                        definition,
                        tool_call_id=self.create_call_id(),
                        arguments=params,
                        signal=controller.signal,
                        on_update=forward_update,
                        operation_bindings=(
                            {"bash_operations": selected_operations}
                            if selected_operations is not None
                            else None
                        ),
                    )
                finally:
                    await observer.close()
                result = bash_result_from_tool_result(tool_result)
            except (RuntimeError, TimeoutError) as exc:
                aborted = "Command aborted" in str(exc) and bool(
                    getattr(controller.signal, "aborted", False)
                )
                error_details = getattr(exc, "tool_result_details", None)
                if isinstance(error_details, Mapping):
                    aborted = aborted or error_details.get("cancelled") is True
                    result = bash_result_from_tool_result(
                        AgentToolResult(
                            content=[
                                TextPart(
                                    type="text",
                                    text=preview or str(exc),
                                )
                            ],
                            details=dict(error_details),
                        )
                    )
                    if not aborted:
                        await self.record_result(
                            command=command,
                            result=result,
                            exclude_from_context=exclude_from_context,
                        )
                        raise
                elif not aborted:
                    raise
                else:
                    result = {
                        "output": preview,
                        "exit_code": None,
                        "cancelled": True,
                        "truncated": False,
                        "full_output_path": None,
                    }

            await self.record_result(
                command=command,
                result=result,
                exclude_from_context=exclude_from_context,
            )
            return result
        except BaseException as error:
            failure = error
            raise
        finally:
            if self._abort_controller is controller:
                self._abort_controller = None
                self._completion = None
            completion.set_result(failure)

    def abort(self) -> None:
        if self._abort_controller is not None:
            self._abort_controller.abort()

    async def wait_for_idle(self) -> None:
        """Join this command invocation, including native cleanup and recording.

        Waiting does not join its caller's entire task, which can itself be
        awaiting Session cleanup. Cancellation of a waiter leaves the original
        command owner and completion handle intact.
        """
        completion = self._completion
        if completion is not None:
            error = await asyncio.shield(completion)
            if error is not None and not isinstance(error, asyncio.CancelledError):
                raise error

    async def record_result(
        self,
        *,
        command: str,
        result: Mapping[str, object],
        exclude_from_context: bool,
    ) -> None:
        await self.append_record(
            command_execution_record_from_result(
                command, result, exclude_from_context=exclude_from_context
            )
        )
        self.refresh_context()


def command_execution_record_from_result(
    command: str,
    result: Mapping[str, object],
    *,
    exclude_from_context: bool,
) -> CommandExecutionRecord:
    """Build the same portable record for persistence and live presentation."""

    exit_code = result.get("exit_code")
    stdout_blob = _session_blob_from_result(result.get("stdout_blob"))
    stderr_blob = _session_blob_from_result(result.get("stderr_blob"))
    retention_error = result.get("artifact_retention_error")
    return CommandExecutionRecord(
        command=command,
        output=str(result.get("output") or ""),
        exit_code=exit_code if type(exit_code) is int else None,
        cancelled=bool(result.get("cancelled", False)),
        truncated=bool(result.get("truncated", False)),
        full_output_path=(
            str(result["full_output_path"])
            if isinstance(result.get("full_output_path"), str)
            and result.get("full_output_path")
            and stdout_blob is None
            and stderr_blob is None
            else None
        ),
        stdout_blob=stdout_blob,
        stderr_blob=stderr_blob,
        exclude_from_context=exclude_from_context,
        metadata=(
            {"artifactRetentionError": retention_error}
            if isinstance(retention_error, str) and retention_error
            else {}
        ),
    )


def bash_result_from_tool_result(tool_result: object) -> dict[str, object]:
    """Normalize a stable workspace Bash result into a transcript record."""

    details = getattr(tool_result, "details", None)
    details = details if isinstance(details, Mapping) else {}
    output = "".join(
        block.text
        for block in getattr(tool_result, "content", ())
        if getattr(block, "type", None) == "text"
        and isinstance(getattr(block, "text", None), str)
    )
    stderr = details.get("stderr")
    if isinstance(stderr, str) and stderr and stderr not in output:
        output = output + stderr
    result: dict[str, object] = {
        "output": output,
        "exit_code": details.get("exit_code"),
        "cancelled": bool(details.get("cancelled", False)),
        "truncated": bool(
            details.get("truncated", False) or details.get("stderr_truncated", False)
        ),
        "full_output_path": details.get("stdout_artifact_path")
        or details.get("stderr_artifact_path"),
    }
    for key in ("stdout_blob", "stderr_blob", "artifact_retention_error"):
        if details.get(key) is not None:
            result[key] = details[key]
    # Preserve existing execution diagnostics. Preview truncation alone cannot
    # establish that stdout/stderr drained completely; do not invent defaults
    # for extension results that did not report these fields.
    for key in ("stdio_complete", "stdio_drain_reason"):
        if key in details:
            result[key] = details[key]
    cleanup = artifact_cleanup_diagnostic(details)
    if cleanup is not None:
        result["artifact_cleanup_error"] = cleanup
    return result


def _session_blob_from_result(value: object) -> SessionBlobRef | None:
    if value is None or isinstance(value, SessionBlobRef):
        return value
    if isinstance(value, Mapping):
        return SessionBlobRef.from_manifest_entry(value)
    raise TypeError("command output blob must be a SessionBlobRef manifest")


def build_bash_verification_report(
    command: str,
    result: Mapping[str, object],
    *,
    blobs: SessionBlobStore,
    output_kind: str,
    output_source: str,
) -> dict[str, object]:
    """Retain complete command evidence in the version 1 report format."""
    truncated = result.get("truncated")
    cancelled = result.get("cancelled")
    stdio_complete = result.get("stdio_complete")
    drain_reason = result.get("stdio_drain_reason")
    if any(type(value) is not bool for value in (truncated, cancelled, stdio_complete)):
        raise ValueError(
            "SDK must explicitly report truncation, cancellation and stdio completeness"
        )
    if drain_reason is not None and not isinstance(drain_reason, str):
        raise ValueError("invalid SDK stdio drain reason")
    outputs = []
    for key in ("stdout_blob", "stderr_blob"):
        value = result.get(key)
        if value is not None and not isinstance(value, (SessionBlobRef, Mapping)):
            raise ValueError("invalid SDK output reference")
        reference = _session_blob_from_result(value)
        if reference is not None:
            blobs.read_bytes(reference)
            outputs.append(reference)
    basis = "sdk-retained-streams"
    output_view = result.get("output")
    if (
        not outputs
        and truncated is False
        and stdio_complete is True
        and drain_reason is None
        and isinstance(output_view, str)
    ):
        # A complete SDK text view does not attest to the original OS bytes.
        outputs.append(
            blobs.put_bytes(
                output_view.encode("utf-8"),
                logical_name="verification/sdk-output.txt",
                kind=output_kind,
                media_type="text/plain; charset=utf-8",
                source=output_source,
            )
        )
        basis = "sdk-text-view"
    report: dict[str, object] = {
        "version": 1,
        "command": command,
        "exit_code": result.get("exit_code"),
        "cancelled": cancelled,
        "truncated": truncated,
        "stdio_complete": stdio_complete,
        "stdio_drain_reason": drain_reason,
        "retention_error": result.get("artifact_retention_error"),
        "output_basis": basis,
        "outputs": [ref.manifest_entry() for ref in outputs],
    }
    report["output_complete"] = _has_complete_verification_output(report, len(outputs))
    return report


def _has_complete_verification_output(
    report: Mapping[str, object], output_count: int
) -> bool:
    return (
        report["stdio_complete"] is True
        and report["stdio_drain_reason"] is None
        and (
            output_count == 2
            if report["output_basis"] == "sdk-retained-streams"
            else output_count == 1 and report["truncated"] is False
        )
    )


def bash_verification_output_refs(report: Mapping[str, object]) -> tuple[SessionBlobRef, ...]:
    """Validate the command report shape and decode the retained output references."""
    required = {
        "version",
        "command",
        "exit_code",
        "cancelled",
        "truncated",
        "stdio_complete",
        "stdio_drain_reason",
        "retention_error",
        "output_basis",
        "output_complete",
        "outputs",
    }
    if not required <= report.keys():
        raise ValueError("verification report fields are missing")
    if (
        report["output_basis"] not in {"sdk-text-view", "sdk-retained-streams"}
        or any(
            type(report[key]) is not bool
            for key in ("cancelled", "truncated", "stdio_complete", "output_complete")
        )
        or (
            report["stdio_drain_reason"] is not None
            and not isinstance(report["stdio_drain_reason"], str)
        )
    ):
        raise ValueError("invalid verification report flags")
    values = report.get("outputs")
    if not isinstance(values, list):
        raise ValueError("invalid verification outputs")
    if any(not isinstance(value, Mapping) for value in values):
        raise ValueError("invalid verification output references")
    return tuple(SessionBlobRef.from_manifest_entry(value) for value in values)


def check_bash_verification_report(
    blobs: SessionBlobStore,
    report: Mapping[str, object],
    outputs: tuple[SessionBlobRef, ...],
) -> bool:
    """Verify output references decoded from the report and its terminal result."""
    for reference in outputs:
        blobs.read_bytes(reference)
    code = report.get("exit_code")
    return (
        _has_complete_verification_output(report, len(outputs))
        and type(code) is int
        and code == 0
        and report.get("cancelled") is False
        and report.get("retention_error") is None
        and report["output_complete"] is True
    )


@dataclass(frozen=True)
class BashExecutionPorts:
    """Product callbacks needed to bind the standard Bash runtime."""

    get_cwd: Callable[[], str]
    get_definition: CommandDefinitionProvider
    execute_definition: CommandToolExecutor
    create_call_id: CommandCallIdFactory
    append_record: AppendCommandRecord
    refresh_context: ContextRefresher
    before_execute: BashCommandHook | None = None
    build_execution_params: CommandParametersBuilder | None = None
    operations: object | None = None


class BashExecutionRuntime:
    """Reusable Product binding over the shared Bash execution mechanics."""

    def __init__(self, ports: BashExecutionPorts, *, shell_path: str = "/bin/bash"):
        self._runtime = BashCommandExecutionRuntime(
            command_name="Bash",
            get_cwd=ports.get_cwd,
            get_definition=ports.get_definition,
            execute_definition=ports.execute_definition,
            build_execution_params=ports.build_execution_params
            or _default_execution_params(shell_path),
            create_call_id=ports.create_call_id,
            append_record=ports.append_record,
            refresh_context=ports.refresh_context,
            before_execute=ports.before_execute,
            operations=ports.operations,
        )

    @property
    def is_running(self) -> bool:
        return self._runtime.is_running

    @property
    def has_pending_messages(self) -> bool:
        return False

    async def execute(
        self,
        command: str,
        *,
        cwd: str | None = None,
        env: list[list[str] | tuple[str, str]]
        | tuple[tuple[str, str], ...]
        | None = None,
        timeout_seconds: float | None = None,
        stdin: str | None = None,
        exclude_from_context: bool = False,
        on_output: CommandOutputCallback | None = None,
        operations: object | None = None,
    ) -> dict[str, object]:
        return await self._runtime.execute(
            command,
            cwd=cwd,
            env=env,
            timeout_seconds=timeout_seconds,
            stdin=stdin,
            exclude_from_context=exclude_from_context,
            on_output=on_output,
            operations=operations,
        )

    async def record_result(
        self,
        *,
        command: str,
        result: Mapping[str, object],
        exclude_from_context: bool = False,
    ) -> None:
        await self._runtime.record_result(
            command=command,
            result=result,
            exclude_from_context=exclude_from_context,
        )

    def abort(self) -> None:
        self._runtime.abort()

    async def wait_for_idle(self) -> None:
        await self._runtime.wait_for_idle()


def _default_execution_params(shell_path: str) -> CommandParametersBuilder:
    def build(command: str, cwd: str) -> Mapping[str, object]:
        return {"command": [shell_path, "-lc", command], "cwd": cwd}

    return build


# Compatibility aliases retained for callers of the former capabilities module.
CommandHook = BashCommandHook
SessionCommandExecutionRuntime = BashCommandExecutionRuntime
UserCommandHookResult = UserBashHookResult
UserCommandRequest = UserBashRequest
command_result_from_tool_result = bash_result_from_tool_result


__all__ = [
    "AppendCommandRecord",
    "BashCommandExecutionRuntime",
    "BashCommandHook",
    "BashExecutionPorts",
    "BashExecutionRuntime",
    "CommandCallIdFactory",
    "CommandDefinitionProvider",
    "CommandHook",
    "CommandOutputCallback",
    "CommandParametersBuilder",
    "CommandToolExecutor",
    "ContextRefresher",
    "SessionCommandExecutionRuntime",
    "UserBashHookResult",
    "UserBashRequest",
    "UserCommandHookResult",
    "UserCommandRequest",
    "bash_result_from_tool_result",
    "bash_verification_output_refs",
    "build_bash_verification_report",
    "check_bash_verification_report",
    "command_execution_record_from_result",
    "command_result_from_tool_result",
]
