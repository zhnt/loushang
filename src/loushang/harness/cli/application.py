"""Product-neutral application coordinator for standard Agent CLI hosts."""

from __future__ import annotations

import argparse
import asyncio
import inspect
import json
import platform
import sys
from collections.abc import Awaitable, Callable, Mapping, Sequence
from contextlib import AbstractContextManager, redirect_stderr
from dataclasses import dataclass, replace
from functools import partial
from io import StringIO
from pathlib import Path
from re import Pattern
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    Protocol,
    TextIO,
    TypeAlias,
    TypeVar,
    cast,
)

from loushang.foundation._owned_tasks import _join_failure_first
from loushang.harness.cli.agent_args import (
    AgentCliArgs,
    AgentCliOperationArgs,
    agent_cli_bootstrap_args,
    agent_tool_selection,
    apply_agent_offline_mode,
    configure_agent_cli_worker_query,
    copy_agent_cli_tool_registry,
    prepare_agent_cli_runtime_options,
    resolve_agent_cli_model_selection,
    resolve_agent_session_dir,
)
from loushang.harness.cli.extension_flags import collect_extension_flags
from loushang.harness.cli.host_operations import (
    AgentCliEarlyOperationPorts,
    run_agent_cli_early_operation,
    run_agent_cli_pre_runtime_operations,
    run_agent_cli_session_listing,
    run_agent_cli_session_operations,
)
from loushang.harness.cli.launch import (
    CliLaunchPlan,
    cli_output_guard_enabled,
    cli_static_error,
    resolve_effective_tui,
)
from loushang.harness.cli.package_lifecycle import (
    FencedPackageCliRoutes,
    _FencedCliLayoutT,
)
from loushang.harness.cli.plugin_explanation import format_plugin_operation_explanation
from loushang.harness.cli.plugin_management import (
    PluginManagementCliBinding,
    _WorkspacePreviewOwner,
)
from loushang.harness.cli.resource_toggles import (
    agent_resource_toggle_request,
    report_agent_resource_settings_errors,
)
from loushang.harness.cli.session_configuration import (
    configure_agent_cli_session,
    model_preference_warning,
)
from loushang.harness.cli.session_resolution import (
    SessionResolutionRuntime,
    configure_agent_cli_session_discovery,
    resolve_agent_cli_continuity_session,
    resolve_agent_cli_session,
)
from loushang.harness.diagnostics.observability_runtime import (
    ProblemSourceResolver,
    startup_observability_context,
)
from loushang.harness.host.product_host import (
    ProductHostLifecycle,
    dispose_runtime_or_session,
    stream_is_tty,
)
from loushang.harness.plugin_management.desired_command import (
    PluginDesiredCommandRepairError,
    PluginDesiredRepairResultV1,
)
from loushang.harness.session.model_preferences import apply_session_model_preference
from loushang.harness.tools.authoring import write_echo_extension_scaffold
from loushang.harness.tools.workspace import (
    ToolPolicyEvaluator,
    WorkspaceToolRuntimeSettings,
    workspace_tool_runtime_settings,
)
from loushang.harness.workspace.paths import resolve_workspace_directory_identity

if TYPE_CHECKING:
    from loushang.harness.approval import ApprovalResolver, InteractiveApprovalResolver
    from loushang.harness.cli.session_resolution import _ContinuitySelection
    from loushang.harness.continuity._binding_lifetime import (
        _ContinuityCompositionLifetime,
    )
    from loushang.harness.scenario.cli import WorkflowCliRunner
    from loushang.harness.session.agent_product_runtime import (
        _ConfiguredSessionResumePlanning,
    )
    from loushang.harness.session.bootstrap_services import BootstrapServices
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry


ArgsT = TypeVar("ArgsT")
StateT = TypeVar("StateT")
RuntimeT = TypeVar("RuntimeT")
SessionT = TypeVar("SessionT")
ResultT = TypeVar("ResultT")
_FencedAgentArgsT = TypeVar("_FencedAgentArgsT", bound=AgentCliOperationArgs)

AgentArgsT = TypeVar("AgentArgsT", bound=AgentCliArgs)
VisibleMethodT = TypeVar("VisibleMethodT")

CliMaybeAsync: TypeAlias = ResultT | Awaitable[ResultT]


@dataclass(frozen=True, slots=True)
class CliParseResult(Generic[ArgsT]):
    args: ArgsT | None
    exit_code: int = 2


@dataclass(frozen=True, slots=True)
class CliPhaseResult(Generic[ResultT]):
    """A phase either continues with a value or exits with a code."""

    value: ResultT | None = None
    exit_code: int | None = None

    def __post_init__(self) -> None:
        if (self.value is None) == (self.exit_code is None):
            raise ValueError("CLI phase result must contain one value or exit code")

    @classmethod
    def continue_with(cls, value: ResultT) -> "CliPhaseResult[ResultT]":
        return cls(value=value)

    @classmethod
    def exit(cls, exit_code: int) -> "CliPhaseResult[ResultT]":
        return cls(exit_code=exit_code)


def cli_options_match_defaults(
    args: AgentCliArgs, defaults: AgentCliArgs, *operation_fields: str
) -> bool:
    """Compare parsed CLI values after removing a standalone operation's inputs."""
    return replace(
        args, **{field: getattr(defaults, field) for field in operation_fields}
    ) == defaults


def run_guarded_cli_operation(
    operation: Callable[[], CliPhaseResult[ResultT]],
    *,
    workspace_guard: Callable[[], None],
    stderr: TextIO,
    coded_errors: tuple[type[Exception], ...],
    unavailable_code: str,
) -> CliPhaseResult[ResultT]:
    """Check the original workspace before execution and before publishing a value."""
    try:
        workspace_guard()
        result = operation()
        if result.exit_code is None:
            workspace_guard()
        return result
    except Exception as error:
        code = getattr(error, "code") if isinstance(error, coded_errors) else unavailable_code
        stderr.write(f"Error: {code}\n")
        return CliPhaseResult.exit(1)


def run_plugin_current_preview(
    args: AgentCliOperationArgs,
    *,
    client: _PluginWorkspaceClient,
    product_id: str,
    choose_composition: Callable[[str | None, Mapping[str, str]], str],
    describe_composition: Callable[[str], Mapping[str, object]],
    coded_errors: tuple[type[Exception], ...],
    settings_stale: Callable[[], Exception],
    stdout: TextIO,
    stderr: TextIO,
) -> int:
    """Publish a read-only preview under the original workspace and settings."""
    from loushang.harness.cli.plugin_preview import format_plugin_current_preview
    from loushang.harness.plugin_management.current_preview import (
        PluginCurrentPreviewRequestV1,
    )

    def project() -> CliPhaseResult[str]:
        query = client.bind_preview()
        configured = query.configured_capabilities()
        composition_set = args.composition_set
        preview_composition_set = args.preview_composition_set
        if (
            preview_composition_set is not None
            and composition_set is not None
            and preview_composition_set != composition_set
        ):
            stderr.write("Error: plugin_preview_composition_conflict\n")
            return CliPhaseResult.exit(2)
        selected = choose_composition(preview_composition_set or composition_set, configured)
        document = format_plugin_current_preview(
            query,
            PluginCurrentPreviewRequestV1(
                correlation_id="cli:preview-current-plugins",
                product_id=product_id,
                scope_id=client.scope_id,
                composition_set_id=selected,
            ),
            requested_composition=lambda: describe_composition(selected),
        )
        if query.configured_capabilities() != configured:
            raise settings_stale()
        return CliPhaseResult.continue_with(document)

    result = run_guarded_cli_operation(
        project,
        workspace_guard=client.assert_workspace_current,
        stderr=stderr,
        coded_errors=coded_errors,
        unavailable_code="plugin_preview_unavailable",
    )
    if result.exit_code is not None:
        return result.exit_code
    assert result.value is not None
    stdout.write(result.value)
    return 0


class _PluginWorkspaceClient(Protocol):
    @property
    def scope_id(self) -> str: ...

    def bind_preview(self) -> _WorkspacePreviewOwner: ...

    def assert_workspace_current(self) -> None: ...

    def explain_operation(
        self, operation_id: str, *, correlation_id: str,
    ) -> dict[str, object]: ...


_PluginClientT = TypeVar("_PluginClientT", bound=_PluginWorkspaceClient)


def run_standalone_plugin_management(
    args: AgentCliOperationArgs,
    *,
    cwd: str | Path | None,
    stdout: TextIO | None,
    stderr: TextIO,
    open_client: Callable[..., _PluginClientT],
    workspace_unavailable: str,
    client_error: type[Exception],
    product_id: str,
    discover: Callable[..., dict[str, object]],
    parse_defaults: Callable[[], AgentCliOperationArgs],
    repair: Callable[[_PluginClientT, str], PluginDesiredRepairResultV1],
    explanation_error: type[Exception],
    preview_error: type[Exception],
    choose_composition: Callable[[str | None, Mapping[str, str]], str],
    describe_composition: Callable[[str], Mapping[str, object]],
    settings_stale: Callable[[], Exception],
) -> int:
    """Resolve and bind the original workspace before dispatching an operator command."""
    from loushang.harness.plugin_management.current_preview import (
        blocked_local_plugin_discovery,
        format_local_plugin_discovery,
    )

    def options_match(fields: tuple[str, ...]) -> bool:
        return cli_options_match_defaults(args, parse_defaults(), "cwd", *fields)

    def format_blocked_discovery(code: str) -> str:
        return format_local_plugin_discovery(
            blocked_local_plugin_discovery(product_id, code), args.discover_local_plugins_format
        )

    try:
        root, identity = resolve_workspace_directory_identity(
            cwd or args.cwd or Path.cwd(),
            unavailable=lambda: ValueError(workspace_unavailable),
        )
        client = open_client(root, expected_workspace_identity=identity)
    except (OSError, RuntimeError, ValueError) as error:
        if isinstance(error, client_error):
            code = getattr(error, "code")
        elif args.discover_local_plugins:
            code = "local_discovery_workspace_unavailable"
        elif args.repair_plugin_desired_operation is not None:
            code = "plugin_repair_workspace_unavailable"
        elif args.explain_plugin_operation is not None:
            code = "plugin_explanation_workspace_unavailable"
        else:
            code = "plugin_preview_workspace_unavailable"
        if args.discover_local_plugins:
            (stdout or sys.stdout).write(format_blocked_discovery(code))
        else:
            stderr.write(f"Error: {code}\n")
        return 1

    output = stdout or sys.stdout
    repair_id = args.repair_plugin_desired_operation
    if repair_id is None and args.discover_local_plugins:
        discovery_fields = (
            "discover_local_plugins", "discover_local_plugins_format", "discover_local_query",
            "discover_local_kind", "discover_local_source", "discover_local_limit",
        )
        if not options_match(discovery_fields):
            stderr.write("Error: local_discovery_operation_conflict\n")
            return 2
        try:
            document = discover(
                client, query=args.discover_local_query, kind=args.discover_local_kind,
                source=args.discover_local_source, limit=args.discover_local_limit,
            )
            output.write(format_local_plugin_discovery(document, args.discover_local_plugins_format))
            return 1 if document["disposition"] == "blocked" else 0
        except (OSError, RuntimeError, ValueError) as error:
            code = getattr(error, "code") if isinstance(error, client_error) else "local_discovery_unavailable"
            output.write(format_blocked_discovery(code))
            return 1
    explanation_id = args.explain_plugin_operation
    if repair_id is None and explanation_id is None:
        if not options_match(("preview_current_plugins", "composition_set", "preview_composition_set")):
            stderr.write("Error: plugin_preview_operation_conflict\n")
            return 2
        return run_plugin_current_preview(
            args, client=client, product_id=product_id,
            choose_composition=choose_composition, describe_composition=describe_composition,
            coded_errors=(client_error, preview_error), settings_stale=settings_stale,
            stdout=output, stderr=stderr,
        )

    repair_requested = repair_id is not None
    label, field = (
        ("plugin_repair", "repair_plugin_desired_operation") if repair_requested
        else ("plugin_explanation", "explain_plugin_operation")
    )
    if not options_match((field,)):
        stderr.write(f"Error: {label}_operation_conflict\n")
        return 2
    operation_id = repair_id if repair_requested else explanation_id
    if not operation_id or operation_id != operation_id.strip():
        stderr.write(f"Error: {label}_invalid_operation\n")
        return 2

    if not repair_requested:
        try:
            document = client.explain_operation(
                operation_id, correlation_id="cli:explain-plugin-operation"
            )
        except (client_error, explanation_error) as error:
            stderr.write(f"Error: {getattr(error, 'code')}\n")
            return 1
        except Exception:
            stderr.write("Error: plugin_explanation_unavailable\n")
            return 1
        output.write(format_plugin_operation_explanation(document))
        return 0

    guard = client.assert_workspace_current
    repair_result = run_guarded_cli_operation(
        lambda: CliPhaseResult.continue_with(repair(client, operation_id)),
        workspace_guard=guard,
        stderr=stderr,
        coded_errors=(client_error, PluginDesiredCommandRepairError),
        unavailable_code="plugin_repair_unavailable",
    )
    if repair_result.exit_code is not None:
        return repair_result.exit_code
    receipt = repair_result.value
    assert receipt is not None
    output.write(json.dumps(receipt.to_dict(), sort_keys=True) + "\n")
    operation = None if receipt.result is None else receipt.result.operation.result
    return 0 if operation is not None and operation.disposition == "succeeded" else 1


class _ExtensionSmoke(Protocol):
    def __call__(
        self, source_file: str, /, *, tool_name: str, arguments: dict[str, object],
        expected_text: str | None,
    ) -> dict[str, object]: ...


def run_authoring_extension_cli(
    argv: Sequence[str] | None,
    *,
    program: str,
    description: str,
    destination_help: str,
    smoke_help: str,
    create_source: Callable[[str], dict[str, object]],
    smoke_source: _ExtensionSmoke,
) -> int:
    """Run the authoring command and emit its original report."""
    parser = argparse.ArgumentParser(prog=program, description=description)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="create one no-replace Extension file")
    init.add_argument("destination", help=destination_help)
    smoke = commands.add_parser("smoke", help=smoke_help)
    smoke.add_argument("source_file")
    smoke.add_argument("--tool", required=True)
    smoke.add_argument(
        "--arguments", default="{}", help="JSON object of tool arguments"
    )
    smoke.add_argument("--expect", help="text expected in the tool result")
    args = parser.parse_args(argv)
    if args.command == "init":
        try:
            report = create_source(args.destination)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
        return 0
    try:
        arguments = json.loads(args.arguments)
    except json.JSONDecodeError as exc:
        parser.error(f"--arguments must be a JSON object: {exc}")
    if not isinstance(arguments, dict) or any(
        not isinstance(key, str) for key in arguments
    ):
        parser.error("--arguments must be a JSON object")
    report = smoke_source(
        args.source_file,
        tool_name=args.tool,
        arguments=arguments,
        expected_text=args.expect,
    )
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["status"] == "passed" else 1


def create_authoring_extension_source(
    destination: str | Path, *, name_pattern: Pattern[str], program: str, profile_id: str,
) -> dict[str, object]:
    """Create a trusted single-file Extension without replacing existing source."""

    source, tool_name = write_echo_extension_scaffold(destination, name_pattern=name_pattern)
    return {
        "sourcePath": str(source),
        "profile": profile_id,
        "sourceLoad": "not_checked",
        "sessionSelection": "not_checked",
        "toolUse": "not_checked",
        "smokeCommand": [
            program,
            "smoke",
            str(source),
            "--tool",
            tool_name,
            "--arguments",
            '{"message":"hello"}',
            "--expect",
            f"{source.stem}: hello",
        ],
    }


@dataclass(frozen=True, slots=True)
class CliBootstrapContext(Generic[ArgsT]):
    raw_argv: tuple[str, ...]
    args: ArgsT
    launch_plan: CliLaunchPlan
    project_root: Path
    stdin: TextIO
    stdout: TextIO
    stderr: TextIO


@dataclass(frozen=True, slots=True)
class CliRuntimeContext(Generic[ArgsT, StateT, RuntimeT]):
    bootstrap: CliBootstrapContext[ArgsT]
    state: StateT
    runtime: RuntimeT


@dataclass(frozen=True, slots=True)
class CliSessionContext(Generic[ArgsT, StateT, RuntimeT, SessionT]):
    bootstrap: CliBootstrapContext[ArgsT]
    args: ArgsT
    launch_plan: CliLaunchPlan
    state: StateT
    runtime: RuntimeT
    session: SessionT


CliOutputGuard: TypeAlias = Callable[[bool], AbstractContextManager[None]]


def format_cli_error(error: BaseException) -> str:
    filename = getattr(error, "filename", None)
    if isinstance(error, OSError):
        strerror = getattr(error, "strerror", None)
        if filename is not None and strerror:
            return f"{strerror}: {filename}"
    code = getattr(error, "code", None)
    if (
        getattr(error, "expose_cli_code", False) is True
        and isinstance(code, str)
        and code
    ):
        return f"{code}: {error}"
    return str(error)


@dataclass(frozen=True)
class AgentCliApplicationState(Generic[AgentArgsT]):
    """Standard state prepared before constructing an Agent Product runtime."""

    args: AgentArgsT
    services: object
    session_dir: Path
    settings_manager: object | None
    tool_registry: object
    approval_resolver: object | None
    tool_policy_evaluator: object | None = None
    plugin_management: PluginManagementCliBinding | None = None


@dataclass(frozen=True)
class AgentCliStatePreparationContext(Generic[AgentArgsT]):
    args: AgentArgsT
    project_root: Path
    session_dir: Path
    services: object
    stdout: TextIO
    stderr: TextIO


@dataclass(frozen=True)
class AgentCliStatePreparationPorts(Generic[AgentArgsT]):
    """Product ports for the standard Agent CLI bootstrap preparation."""

    build_services: Callable[[Path], object]
    product_catalog_operation: Callable[[AgentArgsT], bool]
    pre_runtime_operation: Callable[
        [AgentCliStatePreparationContext[AgentArgsT]],
        CliMaybeAsync[int | None],
    ]
    build_empty_tool_registry: Callable[[], object]
    build_tool_registry: Callable[
        [object, WorkspaceToolRuntimeSettings, object],
        object,
    ]
    policy_factory: Callable[..., ToolPolicyEvaluator]
    build_interactive_approval_resolver: Callable[..., object]
    run_resource_toggle: Callable[..., int | None]
    build_plugin_management: (
        Callable[[Path, object | None], PluginManagementCliBinding | None] | None
    ) = None
    build_plugin_management_read: (
        Callable[[Path, object | None], PluginManagementCliBinding | None] | None
    ) = None
    evaluate_plugin_source: Callable[[str], str | None] | None = None
    is_remote_plugin_source: Callable[[str], bool] | None = None
    on_policy_denied: Callable[[object, str, str | None], None] | None = None
    format_error: Callable[[BaseException], str] = str

    @classmethod
    def standard(
        cls,
        *,
        build_services: Callable[[Path], object],
        product_catalog_operation: Callable[[AgentArgsT], bool],
        pre_runtime_operation: Callable[
            [AgentCliStatePreparationContext[AgentArgsT]], CliMaybeAsync[int | None]
        ],
        build_registry: Callable[..., object],
        build_plugin_management: Callable[[Path, object | None], PluginManagementCliBinding | None],
        build_plugin_management_read: Callable[[Path, object | None], PluginManagementCliBinding | None],
    ) -> AgentCliStatePreparationPorts[AgentArgsT]:
        """Use the shared policy, approval and tools for standard Agent startup."""
        from loushang.harness.cli.host_operations import run_resource_toggle_operation
        from loushang.harness.cli.package_lifecycle import (
            package_source_denial_reason,
            record_cli_package_source_denial,
        )
        from loushang.harness.policy_engine import PolicyEngine
        from loushang.harness.resources.plugins import is_remote_plugin_source
        from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

        return cls(
            build_services=build_services,
            product_catalog_operation=product_catalog_operation,
            pre_runtime_operation=pre_runtime_operation,
            build_empty_tool_registry=WorkspaceToolRegistry,
            build_tool_registry=partial(prepare_agent_cli_registry, build_registry=build_registry),
            policy_factory=PolicyEngine,
            build_interactive_approval_resolver=prepare_agent_cli_interactive_approval,
            run_resource_toggle=run_resource_toggle_operation,
            build_plugin_management=build_plugin_management,
            build_plugin_management_read=build_plugin_management_read,
            evaluate_plugin_source=package_source_denial_reason,
            is_remote_plugin_source=is_remote_plugin_source,
            on_policy_denied=record_cli_package_source_denial,
            format_error=format_cli_error,
        )


def bind_agent_cli_pre_runtime_operations(
    package_routes: FencedPackageCliRoutes[_FencedCliLayoutT],
) -> Callable[..., Awaitable[int | None]]:
    """Bind one-shot CLI operations to the same read-only Package owner."""
    return partial(
        run_agent_cli_pre_runtime_operations,
        open_plugin_management=partial(package_routes.management.bind, read_only=True),
        package_routes=package_routes,
        format_error=format_cli_error,
    )


def prepare_fenced_agent_cli_state(
    *, build_services: Callable[[Path], object], build_registry: Callable[..., object],
    package_routes: FencedPackageCliRoutes[_FencedCliLayoutT], workflow_runner: WorkflowCliRunner,
    product_catalog_operation: Callable[[_FencedAgentArgsT], bool],
) -> AgentCliStatePreparationPorts[_FencedAgentArgsT]:
    """Bind standard CLI startup and Package operations around one management owner."""
    management = package_routes.management
    return AgentCliStatePreparationPorts[_FencedAgentArgsT].standard(
        build_services=build_services,
        product_catalog_operation=product_catalog_operation,
        pre_runtime_operation=partial(
            bind_agent_cli_pre_runtime_operations(package_routes), workflow_runner=workflow_runner,
        ),
        build_registry=build_registry,
        build_plugin_management=partial(management.bind, read_only=False),
        build_plugin_management_read=partial(management.bind, read_only=True),
    )


def prepare_agent_cli_registry(
    services: object,
    runtime_settings: WorkspaceToolRuntimeSettings,
    approval_resolver: object,
    *,
    build_registry: Callable[..., object],
) -> object:
    """Pass the prepared Session services to the Product's registry factory."""
    return build_registry(
        diagnostics_service=getattr(services, "diagnostics_service", None),
        settings_manager=getattr(services, "settings_manager", None),
        approval_resolver=approval_resolver,
        runtime_settings=runtime_settings,
    )


def prepare_agent_cli_interactive_approval(
    fallback: ApprovalResolver | None = None,
) -> InteractiveApprovalResolver:
    from loushang.harness.approval import (
        HeadlessApprovalResolver,
        InteractiveApprovalResolver,
    )

    return InteractiveApprovalResolver(fallback=fallback or HeadlessApprovalResolver(mode="deny"))


async def prepare_agent_cli_application_state(
    context: CliBootstrapContext[AgentArgsT],
    *,
    ports: AgentCliStatePreparationPorts[AgentArgsT],
    services: object | None = None,
) -> CliPhaseResult[AgentCliApplicationState[AgentArgsT]]:
    """Prepare shared resource, session-path, approval, and tool state."""

    args = context.args
    resolved_services = services or ports.build_services(context.project_root)
    settings_manager = getattr(resolved_services, "settings_manager", None)
    toggle_request = agent_resource_toggle_request(args)
    read_only_list = args.list_plugins and toggle_request is None
    management_factory = (
        ports.build_plugin_management_read
        if read_only_list and ports.build_plugin_management_read is not None
        else ports.build_plugin_management
    )
    plugin_management = (
        management_factory(context.project_root, settings_manager)
        if management_factory is not None
        and (args.list_plugins or args.enable_plugins or args.disable_plugins)
        else None
    )
    report_agent_resource_settings_errors(
        args,
        settings_manager,
        stderr=context.stderr,
    )
    toggle_result = ports.run_resource_toggle(
        settings_manager,
        toggle_request,
        stdout=context.stdout,
        stderr=context.stderr,
        plugin_management=plugin_management,
        evaluate_plugin_source=ports.evaluate_plugin_source,
        is_remote_plugin_source=ports.is_remote_plugin_source,
        on_policy_denied=(
            (
                lambda source, reason: ports.on_policy_denied(
                    resolved_services,
                    source,
                    reason,
                )
            )
            if ports.on_policy_denied is not None
            else None
        ),
        format_error=ports.format_error,
    )
    if toggle_result is not None:
        return CliPhaseResult.exit(toggle_result)

    runtime_args = agent_cli_bootstrap_args(
        args,
        product_catalog_operation=ports.product_catalog_operation(args),
    )
    session_dir = resolve_agent_session_dir(
        runtime_args,
        project_root=context.project_root,
        settings_manager=settings_manager,
    )
    pre_runtime_result = await _resolve(
        ports.pre_runtime_operation(
            AgentCliStatePreparationContext(
                args=runtime_args,
                project_root=context.project_root,
                session_dir=session_dir,
                services=resolved_services,
                stdout=context.stdout,
                stderr=context.stderr,
            )
        )
    )
    if pre_runtime_result is not None:
        return CliPhaseResult.exit(pre_runtime_result)

    tool_settings = workspace_tool_runtime_settings(
        settings_manager,
        policy_factory=ports.policy_factory,
    )
    configured_resolver = tool_settings.approval_resolver
    interactive_resolver = invoke_cli_builder(
        ports.build_interactive_approval_resolver,
        required={},
        optional={"fallback": configured_resolver},
    )
    tool_registry = (
        ports.build_empty_tool_registry()
        if runtime_args.no_builtin_tools
        else ports.build_tool_registry(
            resolved_services,
            tool_settings,
            interactive_resolver,
        )
    )
    return CliPhaseResult.continue_with(
        AgentCliApplicationState(
            args=runtime_args,
            services=resolved_services,
            session_dir=session_dir,
            settings_manager=settings_manager,
            tool_registry=tool_registry,
            approval_resolver=interactive_resolver,
            tool_policy_evaluator=tool_settings.policy_engine,
            plugin_management=plugin_management,
        )
    )


async def collect_agent_cli_help_extension_flags(
    raw_argv: Sequence[str],
    *,
    project_root: Path,
    parse_args: Callable[[Sequence[str]], AgentArgsT],
    state_ports: AgentCliStatePreparationPorts[AgentArgsT],
    build_runtime: Callable[
        [AgentArgsT, Path, Path, object, object],
        object,
    ],
    resolve_session: Callable[
        [AgentArgsT, object, Path],
        CliMaybeAsync[object | None],
    ],
    services: object | None = None,
    dispose_runtime: Callable[[object], CliMaybeAsync[None]] | None = None,
) -> dict[str, object]:
    """Discover extension flags using the Product's standard CLI bindings."""

    args = replace(
        parse_args(raw_argv),
        fork=None,
        no_session=True,
    )
    resolved_services = services or state_ports.build_services(project_root)
    runtime: object | None = None
    try:
        session_dir = resolve_agent_session_dir(
            args,
            project_root=project_root,
            settings_manager=getattr(resolved_services, "settings_manager"),
        )
        tool_settings = workspace_tool_runtime_settings(
            getattr(resolved_services, "settings_manager"),
            policy_factory=state_ports.policy_factory,
        )
        tool_registry = (
            state_ports.build_empty_tool_registry()
            if args.no_builtin_tools
            else state_ports.build_tool_registry(
                resolved_services,
                tool_settings,
                tool_settings.approval_resolver,
            )
        )
        runtime = build_runtime(
            args,
            project_root,
            session_dir,
            resolved_services,
            tool_registry,
        )
        session = await _resolve(resolve_session(args, runtime, project_root))
        return collect_extension_flags(session) if session is not None else {}
    except Exception:
        return {}
    finally:
        if runtime is not None and dispose_runtime is not None:
            await _settle_runtime_disposal(dispose_runtime, runtime)


@dataclass(frozen=True)
class CliApplicationPorts(Generic[ArgsT, StateT, RuntimeT, SessionT]):
    """Product bindings for the shared CLI application phase order."""

    parse_args: Callable[
        [Sequence[str], TextIO, Mapping[str, object] | None, bool],
        CliParseResult[ArgsT],
    ]
    initialize_args: Callable[[ArgsT], None]
    launch_plan: Callable[[ArgsT], CliLaunchPlan]
    args_cwd: Callable[[ArgsT], str | None]
    early_operation: Callable[[CliBootstrapContext[ArgsT]], CliMaybeAsync[int | None]]
    validated_operation: Callable[
        [CliBootstrapContext[ArgsT]], CliMaybeAsync[int | None]
    ]
    prepare_state: Callable[
        [CliBootstrapContext[ArgsT]], CliMaybeAsync[CliPhaseResult[StateT]]
    ]
    startup_context: Callable[
        [CliBootstrapContext[ArgsT], StateT], AbstractContextManager[None]
    ]
    build_runtime: Callable[
        [CliBootstrapContext[ArgsT], StateT], CliMaybeAsync[RuntimeT]
    ]
    runtime_operation: Callable[
        [CliRuntimeContext[ArgsT, StateT, RuntimeT]],
        CliMaybeAsync[int | None],
    ]
    resolve_session: Callable[
        [CliRuntimeContext[ArgsT, StateT, RuntimeT]],
        CliMaybeAsync[SessionT | None],
    ]
    collect_extension_flags: Callable[[SessionT], Mapping[str, object]]
    configure_session: Callable[
        [CliSessionContext[ArgsT, StateT, RuntimeT, SessionT]],
        CliMaybeAsync[int | None],
    ]
    session_operations: Callable[
        [CliSessionContext[ArgsT, StateT, RuntimeT, SessionT]],
        CliMaybeAsync[int | None],
    ]
    run_host: Callable[
        [CliSessionContext[ArgsT, StateT, RuntimeT, SessionT]],
        CliMaybeAsync[int],
    ]
    output_guard: CliOutputGuard
    dispose_runtime: Callable[[RuntimeT], CliMaybeAsync[None]] | None = None
    pre_session_bootstrap: Callable[
        [CliRuntimeContext[ArgsT, StateT, RuntimeT]],
        CliMaybeAsync[CliPhaseResult[SessionT] | None],
    ] = lambda _context: None
    format_error: Callable[[BaseException], str] = str


@dataclass(frozen=True)
class AgentCliApplicationBinding(Generic[AgentArgsT]):
    """Product callbacks compiled onto the standard Agent CLI phase runtime."""

    parse_args: Callable[
        [Sequence[str], TextIO, Mapping[str, object] | None, bool],
        CliParseResult[AgentArgsT],
    ]
    launch_plan: Callable[[AgentArgsT], CliLaunchPlan]
    state_ports: AgentCliStatePreparationPorts[AgentArgsT]
    runtime_builder: Callable[..., object]
    format_help: Callable[[Mapping[str, object]], str]
    package_version: Callable[[], str]
    runtime_identity: Callable[[Path], Mapping[str, object]]
    format_runtime_identity: Callable[[Mapping[str, object]], str]
    validated_operation: Callable[
        [CliBootstrapContext[AgentArgsT]], CliMaybeAsync[int | None]
    ]
    startup_context: Callable[
        [
            CliBootstrapContext[AgentArgsT],
            AgentCliApplicationState[AgentArgsT],
        ],
        AbstractContextManager[None],
    ]
    configure_session: Callable[
        [
            CliSessionContext[
                AgentArgsT,
                AgentCliApplicationState[AgentArgsT],
                object,
                object,
            ]
        ],
        CliMaybeAsync[int | None],
    ]
    session_operations: Callable[
        [
            CliSessionContext[
                AgentArgsT,
                AgentCliApplicationState[AgentArgsT],
                object,
                object,
            ]
        ],
        CliMaybeAsync[int | None],
    ]
    run_host: Callable[
        [
            CliSessionContext[
                AgentArgsT,
                AgentCliApplicationState[AgentArgsT],
                object,
                object,
            ]
        ],
        CliMaybeAsync[int],
    ]
    host_lifecycle: ProductHostLifecycle
    services: object | None = None
    dispose_runtime: Callable[[object], CliMaybeAsync[None]] | None = None
    format_error: Callable[[BaseException], str] = format_cli_error
    session_resolution_error: (
        Callable[
            [
                CliRuntimeContext[
                    AgentArgsT, AgentCliApplicationState[AgentArgsT], object
                ]
            ],
            str | None,
        ]
        | None
    ) = None
    pre_session_bootstrap: (
        Callable[
            [
                CliRuntimeContext[
                    AgentArgsT,
                    AgentCliApplicationState[AgentArgsT],
                    object,
                ]
            ],
            CliMaybeAsync[CliPhaseResult[object] | None],
        ]
        | None
    ) = None

    @classmethod
    def standard(
        cls,
        *,
        parse_args: Callable[
            [Sequence[str], TextIO, Mapping[str, object] | None, bool],
            CliParseResult[AgentArgsT],
        ],
        launch_plan: Callable[[AgentArgsT], CliLaunchPlan],
        state_ports: AgentCliStatePreparationPorts[AgentArgsT],
        runtime_builder: Callable[..., object],
        format_help: Callable[[Mapping[str, object]], str],
        package_version: Callable[[], str],
        runtime_identity: Callable[[Path], Mapping[str, object]],
        format_runtime_identity: Callable[[Mapping[str, object]], str],
        validated_operation: Callable[
            [CliBootstrapContext[AgentArgsT]], CliMaybeAsync[int | None]
        ],
        source_resolver: ProblemSourceResolver,
        discover_methods: Callable[[Path], Sequence[VisibleMethodT]],
        compile_method: Callable[[VisibleMethodT], object],
        run_host: Callable[
            [CliSessionContext[AgentArgsT, AgentCliApplicationState[AgentArgsT], object, object]],
            CliMaybeAsync[int],
        ],
        host_lifecycle: ProductHostLifecycle,
        services: object | None,
        pre_session_bootstrap: Callable[
            [CliRuntimeContext[AgentArgsT, AgentCliApplicationState[AgentArgsT], object]],
            CliMaybeAsync[CliPhaseResult[object] | None],
        ],
    ) -> AgentCliApplicationBinding[AgentArgsT]:
        """Bind startup observation, standard Session operations and runtime disposal."""
        return cls(
            parse_args=parse_args,
            launch_plan=launch_plan,
            state_ports=state_ports,
            runtime_builder=runtime_builder,
            format_help=format_help,
            package_version=package_version,
            runtime_identity=runtime_identity,
            format_runtime_identity=format_runtime_identity,
            validated_operation=validated_operation,
            startup_context=partial(
                agent_cli_startup_observability, source_resolver=source_resolver,
            ),
            configure_session=configure_bound_agent_cli_session,
            session_operations=partial(
                run_agent_cli_session_operations,
                discover_methods=discover_methods,
                compile_plan=compile_method,
                evaluate_install_source=state_ports.evaluate_plugin_source,
                on_policy_denied=state_ports.on_policy_denied,
                format_error=state_ports.format_error,
            ),
            run_host=run_host,
            host_lifecycle=host_lifecycle,
            dispose_runtime=partial(
                dispose_runtime_or_session, runtime_method="dispose_session_runtime"
            ),
            services=services,
            pre_session_bootstrap=pre_session_bootstrap,
        )


    @classmethod
    def fenced(
        cls: type[AgentCliApplicationBinding[_FencedAgentArgsT]],
        *,
        parse_args: Callable[
            [Sequence[str], TextIO, Mapping[str, object] | None, bool],
            CliParseResult[_FencedAgentArgsT],
        ],
        launch_plan: Callable[[_FencedAgentArgsT], CliLaunchPlan],
        build_services: Callable[[Path], object],
        build_registry: Callable[..., object],
        package_routes: FencedPackageCliRoutes[_FencedCliLayoutT],
        workflow_runner: WorkflowCliRunner,
        product_catalog_operation: Callable[[_FencedAgentArgsT], bool],
        runtime_builder: Callable[..., object],
        format_help: Callable[[Mapping[str, object]], str],
        package_version: Callable[[], str],
        runtime_identity: Callable[[Path], Mapping[str, object]],
        format_runtime_identity: Callable[[Mapping[str, object]], str],
        validated_operation: Callable[
            [CliBootstrapContext[_FencedAgentArgsT]], CliMaybeAsync[int | None]
        ],
        source_resolver: ProblemSourceResolver,
        discover_methods: Callable[[Path], Sequence[VisibleMethodT]],
        compile_method: Callable[[VisibleMethodT], object],
        run_host: Callable[
            [CliSessionContext[_FencedAgentArgsT, AgentCliApplicationState[_FencedAgentArgsT], object, object]],
            CliMaybeAsync[int],
        ],
        host_lifecycle: ProductHostLifecycle,
        services: object | None,
        pre_session_bootstrap: Callable[
            [CliRuntimeContext[_FencedAgentArgsT, AgentCliApplicationState[_FencedAgentArgsT], object]],
            CliMaybeAsync[CliPhaseResult[object] | None],
        ],
    ) -> AgentCliApplicationBinding[_FencedAgentArgsT]:
        """Bind fenced Package operations to the same standard application lifecycle."""
        state_ports = prepare_fenced_agent_cli_state(
            build_services=build_services, build_registry=build_registry,
            package_routes=package_routes, workflow_runner=workflow_runner,
            product_catalog_operation=product_catalog_operation,
        )
        return cls.standard(
            parse_args=parse_args,
            launch_plan=launch_plan,
            state_ports=state_ports,
            runtime_builder=runtime_builder,
            format_help=format_help,
            package_version=package_version,
            runtime_identity=runtime_identity,
            format_runtime_identity=format_runtime_identity,
            validated_operation=validated_operation,
            source_resolver=source_resolver,
            discover_methods=discover_methods,
            compile_method=compile_method,
            run_host=run_host,
            host_lifecycle=host_lifecycle,
            services=services,
            pre_session_bootstrap=pre_session_bootstrap,
        )


def _run_agent_cli_runtime_operation(
    context: CliRuntimeContext[
        AgentArgsT, AgentCliApplicationState[AgentArgsT], object
    ],
    *,
    format_error: Callable[[BaseException], str],
) -> int | None:
    result = run_agent_cli_session_listing(
        context.state.args,
        context.runtime,
        stdout=context.bootstrap.stdout,
        stderr=context.bootstrap.stderr,
        default_cwd=context.bootstrap.project_root,
        format_error=format_error,
    )
    if result == 0 and context.state.args.export is not None:
        return None
    return result


async def configure_bound_agent_cli_session(
    context: CliSessionContext[
        AgentArgsT, AgentCliApplicationState[AgentArgsT], object, object
    ],
) -> int | None:
    """Apply the standard CLI session options and report model persistence failures."""
    args = context.args
    state = context.state
    return await configure_agent_cli_session(
        context.session,
        session_name=args.session_name,
        extension_flag_values=args.extension_flag_values,
        model_selection=None,
        resolve_model_selection=lambda: resolve_agent_cli_model_selection(
            args,
            getattr(getattr(state.services, "model_registry", None), "ai_registry", None),
        ),
        thinking_level=args.thinking,
        apply_model_selection=lambda session, selection: apply_session_model_preference(
            session, selection, settings_manager=state.settings_manager,
        ),
        model_result_warning=model_preference_warning,
        stderr=context.bootstrap.stderr,
        format_error=format_cli_error,
    )


def agent_cli_startup_observability(
    context: CliBootstrapContext[AgentArgsT], state: AgentCliApplicationState[AgentArgsT], *,
    source_resolver: ProblemSourceResolver,
) -> AbstractContextManager[None]:
    return startup_observability_context(
        args=context.args, services=state.services, cwd=context.project_root, source_resolver=source_resolver,
    )


async def run_agent_cli_continuity_bootstrap(
    context: CliRuntimeContext[AgentArgsT, AgentCliApplicationState[AgentArgsT], object],
    *,
    open_composition: Callable[..., Awaitable[_ContinuityCompositionLifetime]],
    shutdown_continuity: Callable[[object], Awaitable[None]],
    run_picker: Callable[..., Awaitable[_ContinuitySelection | None]],
    cleanup_label: str,
) -> CliPhaseResult[object] | None:
    """Admit an interactive picker and hand its activated Session to the CLI."""
    if context.state.args.resume is not True:
        return None
    bootstrap = context.bootstrap
    if not resolve_effective_tui(
        bootstrap.launch_plan,
        stdin_is_tty=stream_is_tty(bootstrap.stdin),
        stdout_is_tty=stream_is_tty(bootstrap.stdout),
    ):
        raise RuntimeError(
            "--resume without a session reference requires an interactive TUI; "
            "use --continue for the latest session or --resume <session>"
        )
    session = await resolve_agent_cli_continuity_session(
        context.runtime,
        open_composition=lambda: open_composition(
            context.runtime,
            settings_manager=context.state.settings_manager,
            session_dir=context.state.session_dir,
            cwd=bootstrap.project_root,
            all_sessions=context.state.args.all_sessions,
            diagnostics_service=getattr(context.state.services, "diagnostics_service", None),
        ),
        shutdown_continuity=shutdown_continuity,
        run_picker=run_picker,
        stdin=bootstrap.stdin,
        stdout=bootstrap.stdout,
        settings_manager=context.state.settings_manager,
        cleanup_label=cleanup_label,
    )
    if session is None:
        return CliPhaseResult.exit(0)
    return CliPhaseResult.continue_with(session)


def build_agent_cli_application_ports(
    binding: AgentCliApplicationBinding[AgentArgsT],
) -> CliApplicationPorts[
    AgentArgsT,
    AgentCliApplicationState[AgentArgsT],
    object,
    object,
]:
    """Compile Product callbacks without duplicating the CLI phase sequence."""

    early_ports = AgentCliEarlyOperationPorts(
        collect_help_flags=lambda raw_argv, project_root: (
            collect_agent_cli_help_extension_flags(
                raw_argv,
                project_root=project_root,
                parse_args=lambda values: cast(
                    AgentArgsT,
                    binding.parse_args(values, StringIO(), None, True).args,
                ),
                state_ports=binding.state_ports,
                build_runtime=lambda args, cwd, session_dir, services, registry: (
                    invoke_agent_cli_runtime_builder(
                        binding.runtime_builder,
                        args=args,
                        cwd=cwd,
                        session_dir=session_dir,
                        services=services,
                        tool_registry=registry,
                        approval_resolver=None,
                        tool_policy_evaluator=None,
                    )
                ),
                resolve_session=lambda args, runtime, project_root: (
                    resolve_agent_cli_session(
                        args,
                        cast(SessionResolutionRuntime, runtime),
                        project_root,
                    )
                ),
                services=binding.services,
                dispose_runtime=binding.dispose_runtime,
            )
        ),
        format_help=binding.format_help,
        package_version=binding.package_version,
        runtime_identity=binding.runtime_identity,
        format_runtime_identity=binding.format_runtime_identity,
        output_guard=lambda enabled: binding.host_lifecycle.output_guard(
            enabled=enabled
        ),
    )
    return CliApplicationPorts(
        parse_args=binding.parse_args,
        initialize_args=apply_agent_offline_mode,
        launch_plan=binding.launch_plan,
        args_cwd=lambda args: args.cwd,
        early_operation=lambda context: run_agent_cli_early_operation(
            context.args,
            raw_argv=context.raw_argv,
            launch_plan=context.launch_plan,
            project_root=context.project_root,
            stdout=context.stdout,
            stderr=context.stderr,
            ports=early_ports,
        ),
        validated_operation=binding.validated_operation,
        prepare_state=lambda context: prepare_agent_cli_application_state(
            context,
            ports=binding.state_ports,
            services=binding.services,
        ),
        startup_context=binding.startup_context,
        build_runtime=lambda context, state: invoke_agent_cli_runtime_builder(
            binding.runtime_builder,
            args=state.args,
            cwd=context.project_root,
            session_dir=state.session_dir,
            services=state.services,
            tool_registry=state.tool_registry,
            approval_resolver=state.approval_resolver,
            tool_policy_evaluator=state.tool_policy_evaluator,
        ),
        runtime_operation=lambda context: _run_agent_cli_runtime_operation(
            context, format_error=binding.format_error
        ),
        pre_session_bootstrap=(
            binding.pre_session_bootstrap
            if binding.pre_session_bootstrap is not None
            else lambda _context: None
        ),
        resolve_session=lambda context: _resolve_bound_agent_cli_session(
            context,
            session_resolution_error=binding.session_resolution_error,
        ),
        collect_extension_flags=collect_extension_flags,
        configure_session=binding.configure_session,
        session_operations=binding.session_operations,
        run_host=binding.run_host,
        output_guard=lambda enabled: binding.host_lifecycle.output_guard(
            enabled=enabled
        ),
        dispose_runtime=binding.dispose_runtime,
        format_error=binding.format_error,
    )


@dataclass(frozen=True, slots=True)
class AgentCliScreenStartup:
    workspace: Callable[[tuple[str, ...]], Path | None]
    run: Callable[[tuple[str, ...], Path], Awaitable[int]]


@dataclass(frozen=True, slots=True)
class AgentCliEntryLaunch(Generic[AgentArgsT]):
    application: AgentCliApplicationBinding[AgentArgsT]
    run_prepared: Callable[[], Awaitable[int]] | None = None
    screen: AgentCliScreenStartup | None = None


async def run_agent_cli_application(
    argv: Sequence[str],
    *,
    binding: AgentCliApplicationBinding[AgentArgsT],
    cwd: str | Path | None = None,
) -> int:
    """Run one Product binding through the canonical Agent CLI application."""

    application = CliApplicationRuntime(build_agent_cli_application_ports(binding))
    streams = binding.host_lifecycle.streams
    return await application.run(
        argv,
        stdin=streams.stdin,
        stdout=streams.stdout,
        stderr=streams.stderr,
        cwd=cwd,
    )


async def _resolve_bound_agent_cli_session(
    context: CliRuntimeContext[
        AgentArgsT,
        AgentCliApplicationState[AgentArgsT],
        object,
    ],
    *,
    session_resolution_error: (
        Callable[
            [
                CliRuntimeContext[
                    AgentArgsT, AgentCliApplicationState[AgentArgsT], object
                ]
            ],
            str | None,
        ]
        | None
    ),
) -> object:
    if session_resolution_error is not None:
        message = session_resolution_error(context)
        if message is not None:
            raise RuntimeError(message)
    return await resolve_agent_cli_session(
        context.state.args,
        cast(SessionResolutionRuntime, context.runtime),
        context.bootstrap.project_root,
    )


class CliApplicationRuntime(Generic[ArgsT, StateT, RuntimeT, SessionT]):
    """Run the standard two-pass Agent CLI application lifecycle."""

    def __init__(
        self,
        ports: CliApplicationPorts[ArgsT, StateT, RuntimeT, SessionT],
    ) -> None:
        self._ports = ports

    async def run(
        self,
        argv: Sequence[str],
        *,
        stdin: TextIO,
        stdout: TextIO,
        stderr: TextIO,
        cwd: str | Path | None = None,
    ) -> int:
        raw_argv = tuple(argv)
        parsed = self._ports.parse_args(raw_argv, stderr, None, True)
        if parsed.args is None:
            return parsed.exit_code
        bootstrap_args = parsed.args
        self._ports.initialize_args(bootstrap_args)
        project_root = Path(
            cwd or self._ports.args_cwd(bootstrap_args) or Path.cwd()
        ).resolve()
        bootstrap = CliBootstrapContext(
            raw_argv=raw_argv,
            args=bootstrap_args,
            launch_plan=self._ports.launch_plan(bootstrap_args),
            project_root=project_root,
            stdin=stdin,
            stdout=stdout,
            stderr=stderr,
        )

        early_result = await _resolve(self._ports.early_operation(bootstrap))
        if early_result is not None:
            return early_result
        static_error = cli_static_error(bootstrap.launch_plan)
        if static_error is not None:
            stderr.write(f"Error: {static_error}.\n")
            return 2
        validated_result = await _resolve(self._ports.validated_operation(bootstrap))
        if validated_result is not None:
            return validated_result

        with self._ports.output_guard(cli_output_guard_enabled(bootstrap.launch_plan)):
            prepared = await _resolve(self._ports.prepare_state(bootstrap))
        if prepared.exit_code is not None:
            return prepared.exit_code
        state = cast(StateT, prepared.value)

        runtime: RuntimeT | None = None
        try:
            with self._ports.startup_context(bootstrap, state):
                with self._ports.output_guard(
                    cli_output_guard_enabled(bootstrap.launch_plan)
                ):
                    runtime = await _resolve(
                        self._ports.build_runtime(bootstrap, state)
                    )
                runtime_context = CliRuntimeContext(
                    bootstrap=bootstrap,
                    state=state,
                    runtime=runtime,
                )
                with self._ports.output_guard(
                    cli_output_guard_enabled(self._ports.launch_plan(bootstrap_args))
                ):
                    runtime_result = await _resolve(
                        self._ports.runtime_operation(runtime_context)
                    )
                if runtime_result is not None:
                    return runtime_result
                session: SessionT | None
                try:
                    with self._ports.output_guard(
                        cli_output_guard_enabled(bootstrap.launch_plan)
                    ):
                        pre_session = await _resolve(
                            self._ports.pre_session_bootstrap(runtime_context)
                        )
                        if pre_session is not None:
                            if pre_session.exit_code is not None:
                                return pre_session.exit_code
                            session = cast(SessionT, pre_session.value)
                        else:
                            session = await _resolve(
                                self._ports.resolve_session(runtime_context)
                            )
                except (
                    FileNotFoundError,
                    NotADirectoryError,
                    RuntimeError,
                    ValueError,
                ) as error:
                    stderr.write(f"Error: {self._ports.format_error(error)}\n")
                    return 1
            if session is None:
                return 2

            extension_flags = self._ports.collect_extension_flags(session)
            parsed = self._ports.parse_args(
                raw_argv,
                stderr,
                extension_flags,
                False,
            )
            if parsed.args is None:
                return parsed.exit_code
            args = parsed.args
            session_context = CliSessionContext(
                bootstrap=bootstrap,
                args=args,
                launch_plan=self._ports.launch_plan(args),
                state=state,
                runtime=runtime,
                session=session,
            )
            with self._ports.output_guard(
                cli_output_guard_enabled(session_context.launch_plan)
            ):
                configure_result = await _resolve(
                    self._ports.configure_session(session_context)
                )
                if configure_result is not None:
                    return configure_result
                operation_result = await _resolve(
                    self._ports.session_operations(session_context)
                )
                if operation_result is not None:
                    return operation_result
                return await _resolve(self._ports.run_host(session_context))
        finally:
            if runtime is not None and self._ports.dispose_runtime is not None:
                await _settle_runtime_disposal(self._ports.dispose_runtime, runtime)


async def _settle_runtime_disposal(
    dispose: Callable[[RuntimeT], CliMaybeAsync[None]], runtime: RuntimeT
) -> None:
    """Keep a Product cleanup task alive through repeated CLI cancellation."""

    async def run() -> None:
        await _resolve(dispose(runtime))

    await _join_failure_first(asyncio.create_task(run()))


def capture_cli_parse(
    parser: Callable[..., ArgsT],
    argv: Sequence[str],
    stderr: TextIO,
    extension_flags: Mapping[str, object] | None,
    allow_unknown: bool,
) -> CliParseResult[ArgsT]:
    """Run a Product argparse adapter without taking ownership of process stderr."""

    try:
        with redirect_stderr(stderr):
            return CliParseResult(
                parser(
                    argv,
                    extension_flags=extension_flags,
                    allow_unknown=allow_unknown,
                )
            )
    except SystemExit as error:
        code = error.code if isinstance(error.code, int) else 2
        return CliParseResult(args=None, exit_code=code)


def bind_cli_argument_preflight(
    parser: Callable[..., ArgsT], *,
    removed_option: Callable[[tuple[str, ...]], str | None],
    describe_removal: Callable[[str], str],
) -> tuple[
    Callable[[tuple[str, ...], TextIO], bool],
    Callable[[Sequence[str], TextIO, Mapping[str, object] | None, bool], CliParseResult[ArgsT]],
]:
    """Share one rejection rule between early dispatch and argument parsing."""

    def reject(argv: tuple[str, ...], stderr: TextIO) -> bool:
        option = removed_option(argv)
        if option is None:
            return False
        stderr.write(describe_removal(option))
        return True

    def parse(
        argv: Sequence[str], stderr: TextIO,
        extension_flags: Mapping[str, object] | None, allow_unknown: bool,
    ) -> CliParseResult[ArgsT]:
        if reject(tuple(argv), stderr):
            return CliParseResult(args=None, exit_code=2)
        return capture_cli_parse(parser, argv, stderr, extension_flags, allow_unknown)

    return reject, parse


def invoke_cli_builder(
    builder: Callable[..., ResultT],
    *,
    required: Mapping[str, object],
    optional: Mapping[str, object] | None = None,
) -> ResultT:
    """Invoke a Product builder with only supported additive keywords."""

    kwargs = dict(required)
    for name, value in (optional or {}).items():
        if _accepts_keyword(builder, name):
            kwargs[name] = value
    return builder(**kwargs)


_InvocationProfileT = TypeVar("_InvocationProfileT")
_ResumeCompositionT = TypeVar("_ResumeCompositionT")


def build_agent_cli_runtime(
    *,
    args: AgentCliArgs,
    cwd: Path,
    session_dir: Path,
    services: BootstrapServices,
    tool_registry: WorkspaceToolRegistry,
    approval_resolver: object | None,
    tool_policy_evaluator: object | None,
    delegate_name: str,
    load_delegate: Callable[[], Callable[..., object]],
    resolve_invocation: Callable[[str], _InvocationProfileT],
    invocation_service_options: Callable[[_InvocationProfileT], Mapping[str, object]],
    create_services: Callable[..., object],
    build_runtime: Callable[..., RuntimeT],
    select_composition: Callable[[str | None, object], str],
    worker_composition: str,
    worker_tool_name: str,
    worker_invalid_selection: str,
    load_resume_runtime: Callable[[], type[_ConfiguredSessionResumePlanning[Any, Any, _ResumeCompositionT, Any]]],
    resolve_composition: Callable[[str], _ResumeCompositionT],
    missing_resume_composition: str,
    enable_multiagent: bool,
) -> RuntimeT:
    """Construct the selected CLI runtime before publishing its Session discovery."""
    allowed, active = agent_tool_selection(args)
    runtime_registry = copy_agent_cli_tool_registry(
        args, tool_registry, allowed, delegate_name=delegate_name, load_delegate=load_delegate,
    )
    profile_id = getattr(args, "agent_invocation_profile", None)
    profile = resolve_invocation(profile_id) if profile_id is not None else None
    resource_args = replace(args, no_context_files=True) if profile is not None else args
    options = prepare_agent_cli_runtime_options(
        resource_args, session_dir=session_dir, services=services, create_services=create_services,
        create_services_options=invocation_service_options(profile) if profile is not None else None,
        tool_registry=runtime_registry, tool_selection=(allowed, active),
        approval_resolver=approval_resolver, tool_policy_evaluator=tool_policy_evaluator,
    )
    options["enable_multiagent"] = enable_multiagent
    capabilities = getattr(services.settings_manager.get_settings(), "capabilities", {})
    composition = None
    if profile is None:
        requested = getattr(args, "composition_set", None)
        composition = select_composition(requested, capabilities)
        options.update(
            composition_set=composition,
            composition_set_explicit=getattr(args, "composition_set", None) is not None,
            composition_choice_from_cli=True,
        )

    worker_plugin = getattr(args, "worker_query_plugin", None)
    if worker_plugin is not None:
        configure_agent_cli_worker_query(
            args, options, plugin_id=worker_plugin, delegated=profile is not None,
            composition_set=worker_composition, tool_name=worker_tool_name,
            invalid_selection=worker_invalid_selection, platform=sys.platform,
            architecture=platform.machine,
        )
    if composition is not None:
        options["composition_set"] = resolve_composition(composition)
    if profile is not None:
        options["invocation_product_profile"] = profile
    runtime = build_runtime(**options)
    if profile is None:
        from loushang.harness.approval import InteractiveApprovalResolver

        if type(approval_resolver) is InteractiveApprovalResolver and type(runtime) is load_resume_runtime():

            def resolve_current_composition() -> _ResumeCompositionT:
                if composition is None:
                    raise RuntimeError(missing_resume_composition)
                return resolve_composition(composition)

            resume_runtime = cast(
                "_ConfiguredSessionResumePlanning[Any, Any, _ResumeCompositionT, Any]", runtime,
            )
            resume_runtime._configure_cli_embedded_resume(
                approval_owner=approval_resolver, policy_evaluator=tool_policy_evaluator,
                workspace=cwd, resolve_composition=resolve_current_composition,
                read_resource_loader=lambda: services.resource_loader,
            )
    configure_agent_cli_session_discovery(runtime, cwd=cwd, session_dir=session_dir)
    return runtime


def invoke_agent_cli_runtime_builder(
    builder: Callable[..., ResultT],
    *,
    args: AgentCliArgs,
    cwd: Path,
    session_dir: Path,
    services: object,
    tool_registry: object,
    approval_resolver: object | None,
    tool_policy_evaluator: object | None = None,
) -> ResultT:
    """Invoke an Agent runtime builder with the standard CLI arguments."""

    return invoke_cli_builder(
        builder,
        required={
            "args": args,
            "cwd": cwd,
            "session_dir": session_dir,
            "services": services,
            "tool_registry": tool_registry,
        },
        optional={
            "approval_resolver": approval_resolver,
            "tool_policy_evaluator": tool_policy_evaluator,
        },
    )


def _accepts_keyword(callback: Callable[..., object], name: str) -> bool:
    try:
        parameters = inspect.signature(callback).parameters
    except (TypeError, ValueError):
        return False
    parameter = parameters.get(name)
    if parameter is not None and parameter.kind in {
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.KEYWORD_ONLY,
    }:
        return True
    return any(
        candidate.kind is inspect.Parameter.VAR_KEYWORD
        for candidate in parameters.values()
    )


async def _resolve(value: CliMaybeAsync[ResultT]) -> ResultT:
    if inspect.isawaitable(value):
        return await value
    return value


__all__ = [
    "AgentCliApplicationBinding",
    "AgentCliApplicationState",
    "AgentCliStatePreparationContext",
    "AgentCliStatePreparationPorts",
    "CliApplicationPorts",
    "CliApplicationRuntime",
    "CliBootstrapContext",
    "CliOutputGuard",
    "CliParseResult",
    "CliPhaseResult",
    "CliRuntimeContext",
    "CliSessionContext",
    "build_agent_cli_application_ports",
    "capture_cli_parse",
    "collect_agent_cli_help_extension_flags",
    "format_cli_error",
    "invoke_cli_builder",
    "invoke_agent_cli_runtime_builder",
    "prepare_agent_cli_application_state",
    "run_agent_cli_application",
]
