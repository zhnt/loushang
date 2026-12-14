"""Composition binding for standard Agent CLI host modes."""

from __future__ import annotations

import inspect
import sys
from collections.abc import Awaitable, Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Any, Generic, Protocol, TextIO, TypeVar, cast

from loushang.harness.cli.agent_args import (
    AgentCliArgs,
    AgentCliOperationArgs,
    agent_cli_output_mode,
    agent_image_auto_resize,
    resolve_agent_prompt_input,
)
from loushang.harness.cli.application import (
    AgentCliApplicationBinding,
    AgentCliApplicationState,
    AgentCliEntryLaunch,
    AgentCliScreenStartup,
    CliParseResult,
    CliPhaseResult,
    CliSessionContext,
    run_agent_cli_application,
)
from loushang.harness.cli.launch import (
    CliLaunchPlan,
    cli_observability_mode,
    cli_runtime_error,
    resolve_effective_tui,
)
from loushang.harness.cli.package_lifecycle import (
    FencedPackageCliRoutes,
    _FencedCliLayoutT,
    preflight_product_package_wheels,
)
from loushang.harness.cli.parser import (
    RootCommandRoute,
    dispatch_root_command,
    extract_root_command,
    package_mutation_option_requested,
)
from loushang.harness.cli.turns import (
    CliDomainPreparedTurn,
    CliKeywordRunner,
    CliPreparedTurn,
    project_domain_turns_to_cli,
    run_keyword_cli_turns,
)
from loushang.harness.diagnostics.observability_runtime import (
    ProblemSourceResolver,
    session_observability_context,
)
from loushang.harness.host.mode import ModeConfig, ModeName
from loushang.harness.host.product_host import ProductHostLifecycle, stream_is_tty
from loushang.harness.host.prompt_input import PromptInputPlan
from loushang.harness.session.model_resolution import get_resume_model_recovery

ArgsT = TypeVar("ArgsT", bound=AgentCliArgs)
OperationArgsT = TypeVar("OperationArgsT", bound=AgentCliOperationArgs)
StateT = TypeVar("StateT")

PrepareHostInput = Callable[
    [],
    "PreparedAgentCliHostInput | CliPhaseResult[PreparedAgentCliHostInput] | "
    "Awaitable[PreparedAgentCliHostInput | "
    "CliPhaseResult[PreparedAgentCliHostInput]]",
]


@dataclass(frozen=True, slots=True)
class PreparedAgentCliHostInput:
    """Product-prepared turns consumed by standard prompt/plain hosts."""

    turns: tuple[CliPreparedTurn, ...]
    images: object | None = None
    follow_up_messages: tuple[str, ...] = ()
    plan_turns: tuple[object, ...] = ()


@dataclass(frozen=True)
class AgentCliHostRequest:
    """Resolved Product state for one shared Agent CLI host dispatch."""

    launch_plan: CliLaunchPlan
    effective_tui: bool
    runtime: object
    session: object
    stdin: TextIO
    stdout: TextIO
    stderr: TextIO
    project_root: Path
    verbose: bool
    file_input: bool
    workflow_path: Path | None
    workflow_output_mode: str
    work_event_log: object | None
    work_runtime: object | None
    plain_work_port: object | None
    prepare_host_input: PrepareHostInput


@dataclass(frozen=True)
class AgentCliHostRunners:
    """Injected Product adapters around existing shared host components."""

    run_turns: Callable[..., Awaitable[int]]
    mode: CliKeywordRunner
    prompt: CliKeywordRunner
    workflow: Callable[..., object]
    plain: CliKeywordRunner
    rpc: Callable[..., object]
    channel: Callable[..., object]
    tui: Callable[..., object]
    prompt_plan: Callable[..., object]
    plain_plan: Callable[..., object]
    default_mode: CliKeywordRunner
    default_prompt: CliKeywordRunner
    default_plain: CliKeywordRunner
    default_rpc: Callable[..., object]
    product_rpc: Callable[..., object] | None = None


class _BuildApplication(Protocol[ArgsT]):
    def __call__(
        self, *, run_host: Callable[
            [CliSessionContext[ArgsT, AgentCliApplicationState[ArgsT], object, object]],
            Awaitable[int],
        ],
    ) -> AgentCliApplicationBinding[ArgsT]: ...


class _BuildApplicationForHost(Protocol[ArgsT]):
    def __call__(
        self, *,
        host_lifecycle: ProductHostLifecycle,
        run_host: Callable[
            [CliSessionContext[ArgsT, AgentCliApplicationState[ArgsT], object, object]],
            Awaitable[int],
        ],
    ) -> AgentCliApplicationBinding[ArgsT]: ...


def agent_cli_session_observability(
    args: AgentCliArgs, session: object, project_root: Path, mode: str, *,
    source_resolver: ProblemSourceResolver,
) -> AbstractContextManager[None]:
    return session_observability_context(
        args=args, session=session, cwd=project_root, mode=mode, source_resolver=source_resolver,
    )


@dataclass(frozen=True)
class AgentCliSessionHostBinding(Generic[ArgsT, StateT]):
    """Product callbacks around the shared session host composition."""

    stream_is_tty: Callable[[TextIO], bool]
    resolve_work_event_log: Callable[[ArgsT, Path], object | None]
    build_work_runtime: Callable[[object, object], object]
    bind_plain_work_port: Callable[[object], object]
    workflow_path: Callable[[ArgsT], Path | None]
    workflow_output_mode: Callable[[ArgsT], str]
    prepare_host_input: Callable[
        [CliSessionContext[ArgsT, StateT, object, object]],
        PreparedAgentCliHostInput
        | CliPhaseResult[PreparedAgentCliHostInput]
        | Awaitable[
            PreparedAgentCliHostInput | CliPhaseResult[PreparedAgentCliHostInput]
        ],
    ]
    observability_context: Callable[
        [ArgsT, object, Path, str],
        AbstractContextManager[None],
    ]

    def bind(
        self,
        runners: AgentCliHostRunners,
    ) -> Callable[
        [CliSessionContext[ArgsT, StateT, object, object]],
        Awaitable[int],
    ]:
        """Bind Product callbacks to the shared Agent session host."""

        return lambda context: run_agent_cli_session_host(
            context,
            binding=self,
            runners=runners,
        )

    def bind_application_host(
        self: AgentCliSessionHostBinding[ArgsT, AgentCliApplicationState[ArgsT]],
        application: AgentCliApplicationBinding[ArgsT],
        lifecycle: ProductHostLifecycle,
        runners: AgentCliHostRunners,
    ) -> AgentCliApplicationBinding[ArgsT]:
        """Set the host and its streams together for a prepared screen."""
        return replace(
            application, host_lifecycle=lifecycle,
            run_host=self.bind(replace(runners, run_turns=lifecycle.run_turns)),
        )

    def bind_entry_launch(
        self: AgentCliSessionHostBinding[ArgsT, AgentCliApplicationState[ArgsT]],
        build_application: _BuildApplication[ArgsT],
        runners: AgentCliHostRunners,
        *,
        cwd: str | Path | None,
        prepared_screen_runner: Callable[..., Awaitable[int]] | None,
        screen_workspace: Callable[..., Path | None] | None,
        load_screen_runner: Callable[[], Callable[..., Awaitable[int]]],
    ) -> AgentCliEntryLaunch[ArgsT]:
        """Build the application with the same host used by both screen paths."""
        application = build_application(run_host=self.bind(runners))
        if prepared_screen_runner is not None:
            return AgentCliEntryLaunch(
                application, run_prepared=partial(prepared_screen_runner, application, self, runners),
            )
        if screen_workspace is None:
            return AgentCliEntryLaunch(application)

        async def run_screen(raw_argv: tuple[str, ...], workspace: Path) -> int:
            return await load_screen_runner()(
                raw_argv, binding=application, host_binding=self, host_runners=runners,
                project_root=workspace, cwd=cwd,
            )

        streams = application.host_lifecycle.streams
        return AgentCliEntryLaunch(
            application, screen=AgentCliScreenStartup(
                workspace=partial(screen_workspace, stdin=streams.stdin, stdout=streams.stdout, cwd=cwd),
                run=run_screen,
            ),
        )


def bind_agent_cli_root_commands(
    *,
    apphost: Callable[..., Awaitable[int]],
    storage: Callable[..., Awaitable[int]],
    workspace: Callable[..., Awaitable[int]],
    language_servers: Callable[..., Awaitable[int]],
    multiagent: Callable[..., Awaitable[int]],
    services: object | None,
    build_services: Callable[..., object],
    build_tool_registry: Callable[..., object],
) -> tuple[RootCommandRoute, ...]:
    """Bind standard standalone routes before the CLI acquires any Session."""
    from loushang.harness.cli.apphost import extract_apphost_argv
    from loushang.harness.cli.machine_resources import extract_machine_resource_argv
    from loushang.harness.cli.multiagent import extract_multiagent_argv

    service_options = {"services": services, "build_services": build_services}
    return (
        (extract_apphost_argv, apphost, False, {}),
        (extract_machine_resource_argv, storage, False, {}),
        (lambda argv: extract_root_command(argv, "workspace"), workspace, True, {}),
        (lambda argv: extract_root_command(argv, "lsp"), language_servers, True, service_options),
        (
            extract_multiagent_argv, multiagent, True,
            {**service_options, "build_tool_registry": build_tool_registry},
        ),
    )


async def run_agent_cli_entry(
    argv: Sequence[str] | None, *,
    stdin: TextIO | None, stdout: TextIO | None, stderr: TextIO | None,
    cwd: str | Path | None,
    reject_usage: Callable[[tuple[str, ...], TextIO], bool],
    parse_args: Callable[
        [Sequence[str], TextIO, Mapping[str, object] | None, bool],
        CliParseResult[ArgsT],
    ],
    package_routes: FencedPackageCliRoutes[_FencedCliLayoutT],
    services: object | None,
    management_requested: Callable[[tuple[str, ...]], bool],
    run_management: Callable[..., int],
    management_help: Callable[[], str],
    root_commands: Sequence[RootCommandRoute],
    build_host: Callable[[], AgentCliSessionHostBinding[ArgsT, AgentCliApplicationState[ArgsT]]],
    build_application: _BuildApplicationForHost[ArgsT],
    build_runners: Callable[..., AgentCliHostRunners],
    prepared_screen_runner: Callable[..., Awaitable[int]] | None,
    screen_workspace: Callable[..., Path | None] | None,
    load_screen_runner: Callable[[], Callable[..., Awaitable[int]]],
) -> int:
    """Run preflight and standalone commands before acquiring the application host."""
    raw_argv = tuple(argv or ())
    resolved_stderr = stderr or sys.stderr
    if reject_usage(raw_argv, resolved_stderr):
        return 2
    if package_mutation_option_requested(raw_argv):
        candidate = parse_args(raw_argv, resolved_stderr, None, True)
        refusal = preflight_product_package_wheels(
            candidate.args, cwd=cwd,
            require_workspace=partial(package_routes.require_workspace, services=services),
            stderr=resolved_stderr,
        )
        if refusal is not None:
            return refusal
    if management_requested(raw_argv):
        parsed = parse_args(raw_argv, resolved_stderr, None, False)
        if parsed.args is None:
            return parsed.exit_code or 2
        if parsed.args.help:
            (stdout or sys.stdout).write(management_help())
            return 0
        return run_management(parsed.args, cwd=cwd, stdout=stdout, stderr=resolved_stderr)
    command_status = await dispatch_root_command(
        raw_argv, root_commands, stdin=stdin, stdout=stdout or sys.stdout, stderr=resolved_stderr,
        cwd=cwd,
    )
    if command_status is not None:
        return command_status
    lifecycle = ProductHostLifecycle.resolve(stdin=stdin, stdout=stdout, stderr=resolved_stderr)
    launch = build_host().bind_entry_launch(
        partial(build_application, host_lifecycle=lifecycle),
        build_runners(run_turns=lifecycle.run_turns),
        cwd=cwd, prepared_screen_runner=prepared_screen_runner,
        screen_workspace=screen_workspace, load_screen_runner=load_screen_runner,
    )
    if launch.run_prepared is not None:
        return await launch.run_prepared()
    if launch.screen is not None:
        workspace = launch.screen.workspace(raw_argv)
        if workspace is not None:
            return await launch.screen.run(raw_argv, workspace)
    return await run_agent_cli_application(raw_argv, binding=launch.application, cwd=cwd)


def bind_agent_cli_operation_host(
    *,
    prepare_host_input: Callable[
        [CliSessionContext[OperationArgsT, AgentCliApplicationState[OperationArgsT], object, object]],
        CliPhaseResult[PreparedAgentCliHostInput],
    ],
    source_resolver: ProblemSourceResolver,
    open_work_log: Callable[[str | Path | None, Path], object | None],
    build_work_runtime: Callable[[object, object], object],
    bind_plain_work_port: Callable[[object], object],
) -> AgentCliSessionHostBinding[OperationArgsT, AgentCliApplicationState[OperationArgsT]]:
    """Bind standard Method and Work arguments to the shared session host."""
    return AgentCliSessionHostBinding(
        stream_is_tty=stream_is_tty,
        resolve_work_event_log=lambda args, project_root: open_work_log(args.work_log, project_root),
        build_work_runtime=build_work_runtime,
        bind_plain_work_port=bind_plain_work_port,
        workflow_path=lambda args: Path(args.prompt_steps) if args.prompt_steps is not None else None,
        workflow_output_mode=agent_cli_output_mode,
        prepare_host_input=prepare_host_input,
        observability_context=partial(agent_cli_session_observability, source_resolver=source_resolver),
    )


async def run_agent_cli_session_host(
    context: CliSessionContext[ArgsT, StateT, object, object],
    *,
    binding: AgentCliSessionHostBinding[ArgsT, StateT],
    runners: AgentCliHostRunners,
) -> int:
    """Bind a Product session to the existing Agent CLI host dispatcher."""

    bootstrap = context.bootstrap
    args = context.args
    effective_tui = resolve_effective_tui(
        context.launch_plan,
        stdin_is_tty=binding.stream_is_tty(bootstrap.stdin),
        stdout_is_tty=binding.stream_is_tty(bootstrap.stdout),
    )
    work_event_log = binding.resolve_work_event_log(
        args,
        bootstrap.project_root,
    )
    work_runtime = (
        binding.build_work_runtime(context.session, work_event_log)
        if work_event_log is not None
        else None
    )
    plain_work_port = (
        binding.bind_plain_work_port(work_runtime) if work_runtime is not None else None
    )
    mode = cli_observability_mode(
        context.launch_plan,
        effective_tui=effective_tui,
    )
    with binding.observability_context(
        args,
        context.session,
        bootstrap.project_root,
        mode,
    ):
        return await run_agent_cli_host(
            AgentCliHostRequest(
                launch_plan=context.launch_plan,
                effective_tui=effective_tui,
                runtime=context.runtime,
                session=context.session,
                stdin=bootstrap.stdin,
                stdout=bootstrap.stdout,
                stderr=bootstrap.stderr,
                project_root=bootstrap.project_root,
                verbose=args.verbose,
                file_input=bool(args.file_args),
                workflow_path=binding.workflow_path(args),
                workflow_output_mode=binding.workflow_output_mode(args),
                work_event_log=work_event_log,
                work_runtime=work_runtime,
                plain_work_port=plain_work_port,
                prepare_host_input=lambda: binding.prepare_host_input(context),
            ),
            runners,
        )


def prepare_agent_cli_host_input(
    *,
    resolve_input: Callable[[], PromptInputPlan],
    prepare_turns: Callable[[str], Sequence[object]],
    project_cli_turns: Callable[[Sequence[object]], tuple[CliPreparedTurn, ...]],
    project_plan_turns: Callable[
        [Sequence[object], object | None, tuple[str, ...]],
        tuple[object, ...],
    ],
    stderr: TextIO,
    format_error: Callable[[BaseException], str],
    format_preparation_error: Callable[[BaseException], str] | None = None,
    missing_prompt_error: str = (
        "prompt is required for prompt/text/print/json modes."
    ),
) -> CliPhaseResult[PreparedAgentCliHostInput]:
    """Prepare standard Agent host input around Product domain callbacks."""

    try:
        prompt_input = resolve_input()
    except (OSError, UnicodeDecodeError, RuntimeError) as error:
        stderr.write(f"Error: {format_error(error)}\n")
        return CliPhaseResult.exit(1)
    if prompt_input.user_input is None:
        stderr.write(f"Error: {missing_prompt_error}\n")
        return CliPhaseResult.exit(2)
    try:
        turns = tuple(prepare_turns(prompt_input.user_input))
    except ValueError as error:
        formatter = format_preparation_error or format_error
        stderr.write(f"Error: {formatter(error)}\n")
        return CliPhaseResult.exit(1)
    return CliPhaseResult.continue_with(
        PreparedAgentCliHostInput(
            turns=project_cli_turns(turns),
            images=prompt_input.images,
            follow_up_messages=prompt_input.follow_up_messages,
            plan_turns=project_plan_turns(
                turns,
                prompt_input.images,
                prompt_input.follow_up_messages,
            ),
        )
    )


def prepare_agent_cli_session_input(
    context: CliSessionContext[ArgsT, AgentCliApplicationState[ArgsT], object, object],
    *,
    prepare_turns: Callable[[str], Sequence[object]],
    project_plan_turns: Callable[
        [Sequence[CliDomainPreparedTurn], Sequence[object] | None, tuple[str, ...]],
        tuple[object, ...],
    ],
    format_error: Callable[[BaseException], str],
    format_preparation_error: Callable[[BaseException], str],
) -> CliPhaseResult[PreparedAgentCliHostInput]:
    """Read and project the prepared Method or ordinary turns of a live CLI Session."""
    bootstrap = context.bootstrap
    return prepare_agent_cli_host_input(
        resolve_input=lambda: resolve_agent_prompt_input(
            context.args, stdin=bootstrap.stdin, cwd=bootstrap.project_root,
            auto_resize_images=agent_image_auto_resize(context.state.settings_manager),
        ),
        prepare_turns=prepare_turns,
        project_cli_turns=lambda turns: project_domain_turns_to_cli(
            cast(Sequence[CliDomainPreparedTurn], turns)
        ),
        project_plan_turns=lambda turns, images, follow_up: project_plan_turns(
            cast(Sequence[CliDomainPreparedTurn], turns),
            cast(Sequence[object] | None, images),
            follow_up,
        ),
        stderr=bootstrap.stderr,
        format_error=format_error,
        format_preparation_error=format_preparation_error,
    )


async def run_agent_cli_host(
    request: AgentCliHostRequest,
    runners: AgentCliHostRunners,
) -> int:
    """Dispatch one Agent Product host without owning Product preparation."""

    runtime_error = cli_runtime_error(
        request.launch_plan,
        effective_tui=request.effective_tui,
    )
    if runtime_error is not None:
        request.stderr.write(f"Error: {runtime_error}.\n")
        return 2
    if request.effective_tui:
        return await _invoke_with_optional(
            runners.tui,
            required={
                "runtime": request.runtime,
                "session": request.session,
                "stdin": request.stdin,
                "stdout": request.stdout,
                "stderr": request.stderr,
                "verbose": request.verbose,
            },
            optional={},
        )
    mode = request.launch_plan.mode
    if mode == "rpc":
        if request.file_input:
            request.stderr.write(
                "Error: @file arguments are not supported in RPC mode.\n"
            )
            return 2
        rpc = runners.rpc
        if (
            rpc is runners.default_rpc
            and runners.mode is runners.default_mode
            and runners.product_rpc is not None
        ):
            rpc = runners.product_rpc
        if rpc is not runners.default_rpc:
            return await _invoke(
                rpc,
                runtime=request.runtime,
                stdin=request.stdin,
                stdout=request.stdout,
                stderr=request.stderr,
                render_tool_events=request.launch_plan.render_tool_events,
            )
        return await _invoke(
            runners.mode,
            config=ModeConfig(
                mode="rpc",
                render_tool_events=request.launch_plan.render_tool_events,
            ),
            runtime=request.runtime,
            session=request.session,
            user_input=None,
            stdin=request.stdin,
            stdout=request.stdout,
            stderr=request.stderr,
        )
    if mode == "channel":
        return await _invoke(
            runners.channel,
            runtime=request.runtime,
            stdin=request.stdin,
            stdout=request.stdout,
            stderr=request.stderr,
        )
    recovery = get_resume_model_recovery(request.session)
    if recovery is not None:
        if recovery.blocked_reason is not None:
            hint = " Pass --model provider:endpoint:model_id for a compatible model."
            request.stderr.write(f"Error: {recovery.message}{hint}\n")
            return 1
        request.stderr.write(f"Warning: {recovery.message}\n")
    if request.workflow_path is not None:
        return await _invoke(
            runners.workflow,
            runtime=request.runtime,
            session=request.session,
            workflow_path=request.workflow_path,
            cwd=request.project_root,
            stdout=request.stdout,
            stderr=request.stderr,
            verbose=request.verbose,
            output_mode=request.workflow_output_mode,
        )

    prepared = await _resolve(request.prepare_host_input())
    if isinstance(prepared, CliPhaseResult):
        if prepared.exit_code is not None:
            return prepared.exit_code
        host_input = prepared.value
    else:
        host_input = prepared
    if host_input is None:
        raise RuntimeError("Agent CLI host preparation returned no input")

    if request.launch_plan.prompt_requested:
        if (
            runners.prompt is runners.default_prompt
            and request.work_event_log is not None
            and len(host_input.plan_turns) > 1
        ):
            return await _invoke(
                runners.prompt_plan,
                runtime=request.runtime,
                session=request.session,
                turns=host_input.plan_turns,
                stdout=request.stdout,
                stderr=request.stderr,
                verbose=request.verbose,
                work_event_log=request.work_event_log,
                work_runtime=request.work_runtime,
            )
        return await run_keyword_cli_turns(
            host_input.turns,
            run_turns=runners.run_turns,
            runner=runners.prompt,
            input_argument="prompt",
            fixed_arguments={
                "runtime": request.runtime,
                "session": request.session,
                "stdout": request.stdout,
                "stderr": request.stderr,
                "verbose": request.verbose,
                "work_event_log": request.work_event_log,
                "work_runtime": request.work_runtime,
            },
            images=host_input.images,
            follow_up_messages=host_input.follow_up_messages,
            dispose_candidates=(request.runtime, request.session),
        )

    output_mode = "text" if mode == "print" else mode
    if runners.plain is not runners.default_plain:
        return await run_keyword_cli_turns(
            host_input.turns,
            run_turns=runners.run_turns,
            runner=runners.plain,
            input_argument="user_input",
            fixed_arguments={
                "runtime": request.runtime,
                "session": request.session,
                "stdout": request.stdout,
                "stderr": request.stderr,
                "output_mode": output_mode,
                "render_tool_events": request.launch_plan.render_tool_events,
                "work_event_log": request.work_event_log,
            },
            images=host_input.images,
            follow_up_messages=host_input.follow_up_messages,
            dispose_candidates=(request.runtime, request.session),
        )
    if (
        runners.mode is runners.default_mode
        and request.work_event_log is not None
        and len(host_input.plan_turns) > 1
    ):
        return await _invoke(
            runners.plain_plan,
            runtime=request.runtime,
            session=request.session,
            turns=host_input.plan_turns,
            stdout=request.stdout,
            stderr=request.stderr,
            output_mode=output_mode,
            render_tool_events=request.launch_plan.render_tool_events,
            work_event_log=request.work_event_log,
            work_port=request.plain_work_port,
        )
    return await run_keyword_cli_turns(
        host_input.turns,
        run_turns=runners.run_turns,
        runner=runners.mode,
        input_argument="user_input",
        fixed_arguments={
            "config": ModeConfig(
                mode=cast(ModeName, mode),
                render_tool_events=request.launch_plan.render_tool_events,
            ),
            "runtime": request.runtime,
            "session": request.session,
            "stdin": request.stdin,
            "stdout": request.stdout,
            "stderr": request.stderr,
            "work_event_log": request.work_event_log,
            "work_port": request.plain_work_port,
        },
        images=host_input.images,
        follow_up_messages=host_input.follow_up_messages,
        dispose_candidates=(request.runtime, request.session),
    )


async def _invoke(callback: Callable[..., object], **kwargs: object) -> int:
    result = callback(**kwargs)
    if inspect.isawaitable(result):
        result = await result
    if not isinstance(result, int):
        raise TypeError("Agent CLI host runner must return an integer exit code")
    return result


async def _invoke_with_optional(
    callback: Callable[..., object],
    *,
    required: dict[str, object],
    optional: dict[str, object],
) -> int:
    kwargs = dict(required)
    try:
        signature = inspect.signature(callback)
    except (TypeError, ValueError):
        signature = None
    accepts_kwargs = bool(
        signature is not None
        and any(
            parameter.kind is inspect.Parameter.VAR_KEYWORD
            for parameter in signature.parameters.values()
        )
    )
    for name, value in optional.items():
        if value is None:
            continue
        if accepts_kwargs or (signature is not None and name in signature.parameters):
            kwargs[name] = value
    return await _invoke(callback, **kwargs)


async def _resolve(value: Any) -> Any:
    return await value if inspect.isawaitable(value) else value


__all__ = [
    "AgentCliHostRequest",
    "AgentCliHostRunners",
    "AgentCliSessionHostBinding",
    "PreparedAgentCliHostInput",
    "PrepareHostInput",
    "prepare_agent_cli_host_input",
    "run_agent_cli_host",
    "run_agent_cli_session_host",
]
