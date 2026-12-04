"""Coding CLI grammar adapter over the standard Agent-product values."""

from __future__ import annotations

from argparse import SUPPRESS, ArgumentParser, Namespace, RawTextHelpFormatter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, TypeAlias

from loushang.coding.cli.profile import CODING_CLI_PROFILE
from loushang.harness.cli import register_profile_arguments
from loushang.harness.cli.agent_args import AgentCliArgs, parse_product_agent_cli_args
from loushang.harness.cli.method_listing import (
    MethodListingRequest,
    rewrite_method_subcommands,
)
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
    return parse_product_agent_cli_args(
        argv,
        parser=_build_parser(),
        profile=CODING_CLI_PROFILE,
        extension_flags=extension_flags,
        extra_reserved_names=frozenset({_AGENT_INVOCATION_PROFILE_OPTION.lstrip("-")}),
        allow_unknown=allow_unknown,
        rewrite_argv=rewrite_method_subcommands,
        project_product=_project_product_args,
        make_args=CliArgs,
    )


def _project_product_args(namespace: Namespace, values: dict[str, object]) -> None:
    del values["capability"]
    values["capability_modes"] = tuple(namespace.capability)
    values["agent_invocation_profile"] = namespace.agent_invocation_profile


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
