"""Coding CLI application bindings; loaded only when an invocation needs them."""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from dataclasses import replace as replace
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, TextIO

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.adapters.harnesswork import (
    create_coding_work_runtime,
    run_coding_work_channel,
)
from loushang.coding.cli.apphost import (
    run_coding_apphost_command,
)
from loushang.coding.cli.args import (
    CliArgs,
    help_text,
    parse_args,
    plugin_management_option_requested,
    removed_legacy_resource_option,
)
from loushang.coding.cli.startup_route import (
    _cli_launch_plan,
    early_screen_project_root,
)
from loushang.coding.composition.bootstrap import (
    BootstrapServices,
    create_agent_session_runtime,
    create_agent_session_runtime_with_product_policy,
    resolve_cli_composition_choice,
)
from loushang.coding.composition.bootstrap import (
    create_agent_session_services_with_catalog_policy as _create_agent_session_services,
)
from loushang.coding.composition.bootstrap import (
    create_coding_workspace_services as build_default_services,
)
from loushang.coding.composition.capabilities import (
    CODING_LSP_CAPABILITY,
    coding_capability_mount_mode,
)
from loushang.coding.composition.continuity import (
    bind_coding_configured_continuity,
)
from loushang.coding.composition.invocation_profile import (
    CodingAgentInvocationProductProfile as CodingAgentInvocationProductProfile,
)
from loushang.coding.composition.invocation_profile import (
    resolve_coding_agent_invocation_product_profile,
)
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.diagnostics.profile import (
    coding_diagnostic_source,
    coding_runtime_identity,
    format_coding_runtime_identity_text,
)
from loushang.coding.domain import (
    CODING_METHOD_DOMAIN_PROFILE,
)
from loushang.coding.interaction.model_selection import ensure_usable_session_model
from loushang.coding.lsp.discovery import bind_coding_lsp_discovery
from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP
from loushang.coding.package.worker_tool_identity import (
    CODING_WORKER_QUERY_TOOL_NAME,
)
from loushang.coding.plugin_manager.explanation import (
    CodingPluginOperationExplanationError,
)
from loushang.coding.plugin_manager.preview import (
    _PREVIEW_SETTINGS,
    CodingCurrentPreviewError,
)
from loushang.coding.plugin_manager.read_sdk import (
    CodingPluginManagementReadSdkError,
    open_coding_plugin_management_read_client,
)
from loushang.coding.resources.catalog import (
    CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY,
    CodingResourceCatalogAdmissionError,
    prepare_coding_catalog_projection,
)
from loushang.coding.resources.runtime import CodingResourceLoader
from loushang.coding.session.multiagent import (
    coding_agent_type_system_prompt,
    coding_read_only_agent_types,
)
from loushang.coding.ui.mode import run_coding_tui
from loushang.coding.workspace.worktree import create_coding_git_workspace_manager
from loushang.harness.approval import (
    InteractiveApprovalResolver,
)
from loushang.harness.approval import (
    configure_persistent_approval_policy as configure_persistent_approval_policy,
)
from loushang.harness.cli import (
    AgentCliApplicationBinding,
    AgentCliHostRunners,
    distribution_version,
    format_agent_cli_help,
    run_machine_resource_command,
)
from loushang.harness.cli import (
    agent_tool_selection as agent_tool_selection,
)
from loushang.harness.cli import (
    format_cli_error as _format_cli_error,
)
from loushang.harness.cli._coding_plugin_management import (
    CODING_WORKSPACE_PLUGIN_MANAGEMENT,
    bind_coding_fenced_package_cli_routes,
)
from loushang.harness.cli.agent_args import (
    build_agent_cli_tool_registry as build_builtin_tool_registry,
)
from loushang.harness.cli.agent_args import (
    copy_agent_cli_tool_registry as copy_agent_cli_tool_registry,
)
from loushang.harness.cli.agent_args import (
    prepare_agent_cli_runtime_options as prepare_agent_cli_runtime_options,
)
from loushang.harness.cli.agent_host import (
    bind_agent_cli_root_commands,
    run_agent_cli_entry,
)
from loushang.harness.cli.application import (
    bind_cli_argument_preflight,
    build_agent_cli_runtime,
    run_agent_cli_continuity_bootstrap,
    run_standalone_plugin_management,
)
from loushang.harness.cli.git_workspaces import run_git_workspace_command
from loushang.harness.cli.language_server import run_language_server_report
from loushang.harness.cli.multiagent import run_multiagent_command
from loushang.harness.cli.parser import CliCommandUsageError
from loushang.harness.cli.session_resolution import (
    configure_agent_cli_session_discovery as configure_agent_cli_session_discovery,
)
from loushang.harness.host.rpc import run_rpc_host
from loushang.harness.host.rpc.runtime import run_product_rpc_host
from loushang.harness.plugin_management.current_preview import discover_local_plugins
from loushang.harness.scenario.cli import run_workflow_cli
from loushang.harness.session._coding_continuity_lifetime import (
    shutdown_coding_continuity,
)
from loushang.harness.tools import AGENT_DELEGATE_TOOL_NAME
from loushang.harness.tools.workspace import (
    workspace_tool_runtime_settings as workspace_tool_runtime_settings,
)
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
from loushang.harnesstui.continuity import run_continuity_picker
from loushang.harnesstui.conversation.agent_binding import (
    run_agent_mode,
    run_agent_plain_mode,
    run_agent_plain_plan_mode,
    run_agent_plain_prompt,
    run_agent_plain_prompt_plan,
)
from loushang.harnesswork.cli import (
    bind_cli_work_host,
    prepare_method_work_cli_input,
    run_cli_work_log_inspection,
)
from loushang.harnesswork.integrations.session import SessionWorkPromptCommands
from loushang.method import MethodDomainRuntime
from loushang.plugin._coding_data_wheel_validation import validate_coding_data_wheel

_METHOD_DOMAIN = MethodDomainRuntime(profile=CODING_METHOD_DOMAIN_PROFILE)
_run_prompt_steps_workflow = partial(
    run_workflow_cli,
    prepare_agent_session=ensure_usable_session_model,
    command_prefix=("/bin/sh", "-c"),
)


def _open_plugin_rpc_scope():
    from loushang.coding.plugin_manager.read_sdk import _bind_plugin_rpc_routes

    open_scope, _, _ = _bind_plugin_rpc_routes()
    return open_scope()


_run_coding_rpc_host = partial(
    run_product_rpc_host, open_scope=_open_plugin_rpc_scope,
    package_repair_enabled=lambda: os.name == "posix",
)


def _load_cli_delegate_registrar() -> Callable[..., WorkspaceToolRegistry]:
    from loushang.coding.adapters.agent_invocation import (
        register_coding_agent_delegate_tool,
    )

    return register_coding_agent_delegate_tool


if TYPE_CHECKING:
    from loushang.coding.runtime.agent_session_runtime import AgentSessionRuntime


def _load_cli_resume_runtime() -> type[AgentSessionRuntime]:
    from loushang.coding.runtime.agent_session_runtime import AgentSessionRuntime

    return AgentSessionRuntime


def default_runtime_builder(
    *,
    args: CliArgs,
    cwd: Path,
    session_dir: Path,
    services: BootstrapServices,
    tool_registry: WorkspaceToolRegistry,
    approval_resolver: InteractiveApprovalResolver | None = None,
    tool_policy_evaluator: object | None = None,
):
    return build_agent_cli_runtime(
        args=args, cwd=cwd, session_dir=session_dir, services=services,
        tool_registry=tool_registry, approval_resolver=approval_resolver,
        tool_policy_evaluator=tool_policy_evaluator,
        delegate_name=AGENT_DELEGATE_TOOL_NAME, load_delegate=_load_cli_delegate_registrar,
        resolve_invocation=resolve_coding_agent_invocation_product_profile,
        create_services=_create_agent_session_services,
        build_runtime=create_agent_session_runtime_with_product_policy,
        select_composition=resolve_cli_composition_choice,
        worker_composition="coding-standard",
        worker_tool_name=CODING_WORKER_QUERY_TOOL_NAME,
        worker_invalid_selection=(
            "Worker query requires a persisted Linux or Windows x86-64 Coding "
            "standard print or text Session with Tools enabled"
        ),
        load_resume_runtime=_load_cli_resume_runtime,
        resolve_composition=resolve_coding_composition_set,
        missing_resume_composition="Coding Resume composition is unavailable",
        enable_multiagent=True,
    )


def _build_renderer(stdout: TextIO, stderr: TextIO) -> object:
    from loushang.coding.presentation.tui.plain import PlainCodingUiRenderer

    return PlainCodingUiRenderer(stdout=stdout, stderr=stderr)


_PROMPT_COMMANDS = SessionWorkPromptCommands(
    build_renderer=_build_renderer,
    prepare_session=ensure_usable_session_model,
    open_work=create_coding_work_runtime,
    plain_prompt=run_agent_plain_prompt,
    plain_prompt_plan=run_agent_plain_prompt_plan,
)
run_prompt_command = _PROMPT_COMMANDS.run_prompt_command
run_prompt_plan_command = _PROMPT_COMMANDS.run_prompt_plan_command


run_coding_multiagent_command = partial(
    run_multiagent_command,
    runtime_builder=create_agent_session_runtime,
    read_agent_types=coding_read_only_agent_types,
    role_prompt=coding_agent_type_system_prompt,
    product_label="Coding",
)


run_coding_workspace_command = partial(
    run_git_workspace_command,
    usage_error=CliCommandUsageError,
    manager_factory=create_coding_git_workspace_manager,
    program="loushang workspace",
    description="Review and explicitly hand off retained Coding workspaces.",
)


run_coding_lsp_command = partial(
    run_language_server_report,
    usage_error=CliCommandUsageError,
    read_mount_mode=coding_capability_mount_mode,
    bind_discovery=bind_coding_lsp_discovery,
    program="loushang lsp",
    description="Inspect Coding LSP configuration without starting a server.",
    capability=CODING_LSP_CAPABILITY,
    missing_message=(
        "Doctor: no language server is available; install a Product "
        "default or configure .loushang/lsp.json.\n"
    ),
)


async def run_cli(
    argv: list[str] | tuple[str, ...] | None = None,
    *,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
    cwd: str | Path | None = None,
    services: BootstrapServices | Any | None = None,
    runtime_builder=default_runtime_builder,
    mode_runner=run_agent_mode,
    prompt_runner=run_prompt_command,
    workflow_runner=_run_prompt_steps_workflow,
    print_runner=run_agent_plain_mode,
    rpc_runner=run_rpc_host,
    channel_runner=run_coding_work_channel,
    tui_runner=run_coding_tui,
    continuity_runner=run_continuity_picker,
    multiagent_runner=run_coding_multiagent_command,
    workspace_runner=run_coding_workspace_command,
    lsp_runner=run_coding_lsp_command,
    machine_resource_runner=run_machine_resource_command,
    apphost_runner=run_coding_apphost_command,
    _prepared_screen_runner: Any = None,
) -> int:
    root_commands = bind_agent_cli_root_commands(
        apphost=apphost_runner, storage=machine_resource_runner,
        workspace=workspace_runner, language_servers=lsp_runner, multiagent=multiagent_runner,
        services=services, build_services=build_default_services,
        build_tool_registry=build_builtin_tool_registry,
    )

    build_host = partial(
        bind_cli_work_host,
        open_work=create_coding_work_runtime,
        prepare_host_input=_prepare_coding_host_input,
        source_resolver=coding_diagnostic_source,
    )
    build_runners = partial(
        AgentCliHostRunners,
        mode=mode_runner,
        prompt=prompt_runner,
        workflow=workflow_runner,
        plain=print_runner,
        rpc=rpc_runner,
        product_rpc=_run_coding_rpc_host,
        channel=channel_runner,
        tui=tui_runner,
        prompt_plan=run_prompt_plan_command,
        plain_plan=run_agent_plain_plan_mode,
        default_mode=run_agent_mode,
        default_prompt=run_prompt_command,
        default_plain=run_agent_plain_mode,
        default_rpc=run_rpc_host,
    )

    build_application: Callable[..., AgentCliApplicationBinding[CliArgs]] = partial(
        AgentCliApplicationBinding[CliArgs].bind_fenced(
            build_services=build_default_services, build_registry=build_builtin_tool_registry,
            package_routes=_CODING_FENCED_CLI_ROUTES, workflow_runner=workflow_runner,
            product_catalog_operation=lambda args: args.method_listing.requested,
        ),
        parse_args=_parse_application_args,
        launch_plan=_cli_launch_plan,
        runtime_builder=runtime_builder,
        format_help=_help_text,
        package_version=lambda: distribution_version("loushang"),
        runtime_identity=lambda project_root: coding_runtime_identity(cwd=project_root),
        format_runtime_identity=format_coding_runtime_identity_text,
        validated_operation=partial(run_cli_work_log_inspection, format_error=_format_cli_error),
        source_resolver=coding_diagnostic_source,
        discover_methods=_METHOD_DOMAIN.discover_methods,
        compile_method=_METHOD_DOMAIN.compile_method,
        services=services,
        pre_session_bootstrap=partial(
            run_agent_cli_continuity_bootstrap,
            open_composition=bind_coding_configured_continuity,
            shutdown_continuity=shutdown_coding_continuity,
            run_picker=continuity_runner,
            cleanup_label="Coding Continuity bootstrap cleanup",
        ),
    )

    return await run_agent_cli_entry(
        argv, stdin=stdin, stdout=stdout, stderr=stderr, cwd=cwd,
        reject_usage=_reject_removed_legacy_resource_input, parse_args=_parse_application_args,
        package_routes=_CODING_FENCED_CLI_ROUTES, services=services,
        management_requested=plugin_management_option_requested, management_help=help_text,
        run_management=partial(
            run_standalone_plugin_management,
            open_client=open_coding_plugin_management_read_client,
            workspace_unavailable="Coding management workspace is unavailable",
            client_error=CodingPluginManagementReadSdkError, product_id=CODING_PRODUCT_ID,
            discover=partial(
                discover_local_plugins, product_id=CODING_PRODUCT_ID,
                artifact_kinds=frozenset({"skill", "prompt"}),
                validate_artifact=validate_coding_data_wheel,
                capture_settings=_PREVIEW_SETTINGS.disabled_skills,
                create_catalog_loader=CodingResourceLoader,
                native_catalog_source_policy=CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY,
                prepare_catalog=prepare_coding_catalog_projection,
                catalog_admission_error=CodingResourceCatalogAdmissionError,
            ),
            parse_defaults=lambda: parse_args([]),
            repair=CODING_WORKSPACE_PLUGIN_MANAGEMENT.repair_desired,
            explanation_error=CodingPluginOperationExplanationError,
            preview_error=CodingCurrentPreviewError,
            choose_composition=resolve_cli_composition_choice,
            describe_composition=lambda selected: resolve_coding_composition_set(selected).requested_preview(),
            settings_stale=lambda: CodingCurrentPreviewError(code="plugin_preview_settings_stale"),
        ),
        root_commands=root_commands,
        build_host=build_host, build_application=build_application, build_runners=build_runners,
        prepared_screen_runner=_prepared_screen_runner,
        screen_workspace=early_screen_project_root if tui_runner is run_coding_tui else None,
        load_screen_runner=_load_screen_runner,
    )


def _load_screen_runner():
    from loushang.coding.cli.screen_startup import run_screen_first_cli

    return run_screen_first_cli


_reject_removed_legacy_resource_input, _parse_application_args = bind_cli_argument_preflight(
    parse_args,
    removed_option=removed_legacy_resource_option,
    describe_removal=lambda option: (
        "Error: coding_legacy_resource_input_removed: "
        f"{option} is no longer supported; use native "
        ".loushang/resources roots or a verified Plugin with exact "
        "contribution declarations.\n"
    ),
)


_CODING_FENCED_CLI_ROUTES = bind_coding_fenced_package_cli_routes(product_bootstrap=_FRESH_BOOTSTRAP)


_prepare_coding_host_input = partial(
    prepare_method_work_cli_input,
    make_domain=lambda _: _METHOD_DOMAIN,
    format_error=_format_cli_error,
    method_list_command="loushang method list",
)


def _help_text(extension_flags: Mapping[str, object] | None = None) -> str:
    return format_agent_cli_help(help_text(), extension_flags=extension_flags)
