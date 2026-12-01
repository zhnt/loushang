"""Coding CLI grammar adapter over the standard Agent-product values."""

from __future__ import annotations

from argparse import SUPPRESS, ArgumentParser, RawTextHelpFormatter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, TypeAlias

from loushang.coding.cli.profile import CODING_CLI_PROFILE
from loushang.harness.cli import (
    extract_unknown_long_options,
    project_extension_flag_values,
    register_extension_flag_arguments,
    register_profile_arguments,
)
from loushang.harness.cli.agent_args import (
    AgentCliArgs,
    agent_cli_argument_values,
    normalize_agent_cli_argv,
)
from loushang.harness.cli.method_listing import MethodListingRequest
from loushang.harness.cli.parser import root_option_requested
from loushang.harness.config.agent import CapabilityMountMode
from loushang.harness.extensions.types import RegisteredFlag, ResolvedFlag

MethodListFormat = Literal["tsv", "json"]
MethodShowFormat = Literal["text", "json"]
MethodPlanShowFormat = Literal["text", "json"]
WorkLogInspectFormat = Literal["text", "json", "plans", "plans-json"]
AgentInvocationProfile = Literal["read-only-v1"]
ExtensionFlag: TypeAlias = RegisteredFlag | ResolvedFlag
_AGENT_INVOCATION_PROFILE_OPTION = "--agent-invocation-profile"
_PLUGIN_MANAGEMENT_OPTIONS = (
    "--preview-current-plugins",
    "--discover-local-plugins",
    "--explain-plugin-operation",
    "--repair-plugin-desired-operation",
)
_BUILTIN_FLAG_NAMES = CODING_CLI_PROFILE.option_names | frozenset(
    {_AGENT_INVOCATION_PROFILE_OPTION.lstrip("-")}
)
_REMOVED_LEGACY_RESOURCE_OPTIONS = frozenset(
    {
        "--extension",
        "-e",
        "--no-extensions",
        "-ne",
        "--skill",
        "--no-skills",
        "-ns",
        "--prompt-template",
        "--no-prompt-templates",
        "-np",
        "--theme",
        "--no-themes",
        "--resource-authority-mode",
    }
)


@dataclass(frozen=True)
class CliArgs(AgentCliArgs):
    """Standard Agent CLI values plus Coding's Method/Work additions."""

    capability_modes: tuple[tuple[str, CapabilityMountMode], ...]
    agent_invocation_profile: AgentInvocationProfile | None
    method: str | None
    no_method: bool
    prompt_steps: str | None
    list_methods: bool
    list_methods_format: MethodListFormat
    show_method: str | None
    show_method_format: MethodShowFormat
    show_method_plan: str | None
    show_method_plan_format: MethodPlanShowFormat
    work_log: str | None
    work_log_inspect: str | None
    work_log_run: str | None
    work_log_inspect_format: WorkLogInspectFormat
    preview_current_plugins: bool
    composition_set: str | None
    worker_query_plugin: str | None
    preview_composition_set: str | None
    discover_local_plugins: bool
    discover_local_plugins_format: Literal["text", "json"]
    discover_local_query: str
    discover_local_kind: Literal["all", "plugin", "skill", "prompt", "theme"]
    discover_local_source: Literal["all", "project_local", "user_global", "local", "builtin"]
    discover_local_limit: int
    explain_plugin_operation: str | None
    repair_plugin_desired_operation: str | None

    @property
    def method_listing(self) -> MethodListingRequest:
        return MethodListingRequest(
            list_methods=self.list_methods,
            list_format=self.list_methods_format,
            show_method=self.show_method,
            show_format=self.show_method_format,
            show_method_plan=self.show_method_plan,
            show_plan_format=self.show_method_plan_format,
        )


def build_parser() -> ArgumentParser:
    return _build_parser()


def help_text() -> str:
    return _build_parser().format_help()


def removed_legacy_resource_option(
    argv: list[str] | tuple[str, ...],
) -> str | None:
    """Return the first removed raw Resource option before ``--``."""

    for value in argv:
        if value == "--":
            return None
        option = value.split("=", 1)[0]
        if option in _REMOVED_LEGACY_RESOURCE_OPTIONS:
            return option
        if value.startswith("-e") and not value.startswith("--") and value != "-e":
            return "-e"
    return None


def current_preview_option_requested(argv: tuple[str, ...]) -> bool:
    """Find the preview option without mistaking explicit prompt values for it."""

    return root_option_requested(argv, CODING_CLI_PROFILE, ("--preview-current-plugins",))


def local_discovery_option_requested(argv: tuple[str, ...]) -> bool:
    """Find the read-only local inventory route before service initialization."""

    return root_option_requested(argv, CODING_CLI_PROFILE, ("--discover-local-plugins",))


def plugin_explanation_option_requested(argv: tuple[str, ...]) -> bool:
    """Find the operation explanation option before service initialization."""

    return root_option_requested(argv, CODING_CLI_PROFILE, ("--explain-plugin-operation",))


def plugin_repair_option_requested(argv: tuple[str, ...]) -> bool:
    """Find the explicit Desired State repair route before Session startup."""

    return root_option_requested(
        argv, CODING_CLI_PROFILE, ("--repair-plugin-desired-operation",)
    )


def plugin_management_option_requested(argv: tuple[str, ...]) -> bool:
    return root_option_requested(argv, CODING_CLI_PROFILE, _PLUGIN_MANAGEMENT_OPTIONS)


def package_mutation_option_requested(argv: tuple[str, ...]) -> bool:
    return any(
        argument.partition("=")[0]
        in {"--install-package", "--update-package", "--uninstall-package"}
        for argument in argv
    )


def parse_args(
    argv: list[str] | tuple[str, ...],
    *,
    extension_flags: Mapping[str, ExtensionFlag] | None = None,
    allow_unknown: bool = False,
) -> CliArgs:
    parser = _build_parser()
    registered_extension_flags = register_extension_flag_arguments(
        parser,
        dict(extension_flags or {}),
        reserved_names=_BUILTIN_FLAG_NAMES,
    )
    raw_argv = normalize_agent_cli_argv(
        _rewrite_method_subcommands(list(argv))
    )
    if allow_unknown:
        filtered_argv, unknown_flags = extract_unknown_long_options(
            raw_argv,
            known_names=_BUILTIN_FLAG_NAMES
            | frozenset(registered_extension_flags),
        )
        namespace = parser.parse_intermixed_args(filtered_argv)
    else:
        namespace = parser.parse_intermixed_args(raw_argv)
        unknown_flags = {}

    extension_flag_values = project_extension_flag_values(
        namespace,
        registered_extension_flags,
    )

    return CliArgs(
        **agent_cli_argument_values(
            namespace,
            unknown_flags=unknown_flags,
            extension_flag_values=extension_flag_values,
        ),
        capability_modes=tuple(namespace.capability),
        agent_invocation_profile=namespace.agent_invocation_profile,
        method=namespace.method,
        no_method=namespace.no_method,
        prompt_steps=namespace.prompt_steps,
        list_methods=namespace.list_methods,
        list_methods_format=namespace.list_methods_format,
        show_method=namespace.show_method,
        show_method_format=namespace.show_method_format,
        show_method_plan=namespace.show_method_plan,
        show_method_plan_format=namespace.show_method_plan_format,
        work_log=namespace.work_log,
        work_log_inspect=namespace.work_log_inspect,
        work_log_run=namespace.work_log_run,
        work_log_inspect_format=namespace.work_log_inspect_format,
        preview_current_plugins=namespace.preview_current_plugins,
        composition_set=namespace.composition_set,
        worker_query_plugin=namespace.worker_query_plugin,
        preview_composition_set=namespace.preview_composition_set,
        discover_local_plugins=namespace.discover_local_plugins,
        discover_local_plugins_format=namespace.discover_local_plugins_format,
        discover_local_query=namespace.discover_local_query,
        discover_local_kind=namespace.discover_local_kind,
        discover_local_source=namespace.discover_local_source,
        discover_local_limit=namespace.discover_local_limit,
        explain_plugin_operation=namespace.explain_plugin_operation,
        repair_plugin_desired_operation=namespace.repair_plugin_desired_operation,
    )


def _build_parser() -> ArgumentParser:
    parser = ArgumentParser(
        prog="python -m loushang.coding.cli",
        add_help=False,
        formatter_class=RawTextHelpFormatter,
    )
    parser.add_argument("messages", nargs="*")
    register_profile_arguments(parser, CODING_CLI_PROFILE)
    parser.add_argument(
        _AGENT_INVOCATION_PROFILE_OPTION,
        choices=("read-only-v1",),
        default=None,
        help=SUPPRESS,
    )
    parser.set_defaults(
        extension=[],
        no_extensions=False,
        skill=[],
        no_skills=False,
        prompt_template=[],
        no_prompt_templates=False,
        theme=[],
        no_themes=False,
    )
    return parser


def _rewrite_method_subcommands(argv: list[str]) -> list[str]:
    method_index = _method_subcommand_index(argv)
    if method_index is None or len(argv) <= method_index + 1:
        return argv
    prefix = argv[:method_index]
    command = argv[method_index + 1]
    suffix = argv[method_index + 2 :]
    if command == "list":
        return [*prefix, "--list-methods", *suffix]
    if command == "show" and suffix:
        return [*prefix, "--show-method", suffix[0], *suffix[1:]]
    if command == "plan" and len(suffix) >= 2 and suffix[0] == "show":
        return [
            *prefix,
            "--show-method-plan",
            suffix[1],
            *_rewrite_method_plan_show_options(suffix[2:]),
        ]
    return argv


def _rewrite_method_plan_show_options(argv: list[str]) -> list[str]:
    rewritten: list[str] = []
    index = 0
    while index < len(argv):
        token = argv[index]
        if token == "--format":
            rewritten.append("--show-method-plan-format")
            if index + 1 < len(argv):
                rewritten.append(argv[index + 1])
                index += 2
                continue
        rewritten.append(token)
        index += 1
    return rewritten


def _method_subcommand_index(argv: list[str]) -> int | None:
    if argv and argv[0] == "method":
        return 0
    if len(argv) >= 3 and argv[0] == "--cwd" and argv[2] == "method":
        return 2
    if len(argv) >= 2 and argv[0].startswith("--cwd=") and argv[1] == "method":
        return 1
    return None


__all__ = [
    "CliArgs",
    "ExtensionFlag",
    "build_parser",
    "current_preview_option_requested",
    "local_discovery_option_requested",
    "plugin_explanation_option_requested",
    "plugin_repair_option_requested",
    "help_text",
    "parse_args",
]
