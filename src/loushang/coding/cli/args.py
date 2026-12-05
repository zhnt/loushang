"""Coding CLI grammar adapter over the standard Agent-product values."""

from __future__ import annotations

from argparse import SUPPRESS, ArgumentParser, Namespace
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, TypeAlias

from loushang.coding.cli.profile import CODING_CLI_PROFILE
from loushang.harness.cli.agent_args import (
    AgentCliOperationArgs,
    MethodListFormat,  # noqa: F401 (CLI argument annotation)
    MethodPlanShowFormat,  # noqa: F401 (CLI argument annotation)
    MethodShowFormat,  # noqa: F401 (CLI argument annotation)
    WorkLogInspectFormat,  # noqa: F401 (CLI argument annotation)
    parse_product_agent_cli_args,
)
from loushang.harness.cli.method_listing import (
    rewrite_method_subcommands,
)
from loushang.harness.cli.parser import (
    build_parser as build_profile_parser,
)
from loushang.harness.cli.parser import (
    package_mutation_option_requested as package_mutation_option_requested,
)
from loushang.harness.cli.parser import (
    removed_root_option,
    root_option_requested,
)
from loushang.harness.cli.profile import PLUGIN_MANAGEMENT_ROOT_OPTIONS
from loushang.harness.config.agent import CapabilityMountMode as CapabilityMountMode
from loushang.harness.extensions.types import RegisteredFlag, ResolvedFlag

AgentInvocationProfile = Literal["read-only-v1"]
ExtensionFlag: TypeAlias = RegisteredFlag | ResolvedFlag
_AGENT_INVOCATION_PROFILE_OPTION = "--agent-invocation-profile"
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
class CliArgs(AgentCliOperationArgs):
    """Standard operation arguments with Coding's invocation Profile."""

    agent_invocation_profile: AgentInvocationProfile | None


CliArgs.__annotations__ = {**AgentCliOperationArgs.__annotations__, **CliArgs.__annotations__}


def build_parser() -> ArgumentParser:
    return _build_parser()


def help_text() -> str:
    return _build_parser().format_help()


def removed_legacy_resource_option(
    argv: list[str] | tuple[str, ...],
) -> str | None:
    """Return the first removed raw Resource option before ``--``."""

    return removed_root_option(argv, _REMOVED_LEGACY_RESOURCE_OPTIONS, attached_short="-e")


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
    return root_option_requested(argv, CODING_CLI_PROFILE, PLUGIN_MANAGEMENT_ROOT_OPTIONS)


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
    parser = build_profile_parser(
        CODING_CLI_PROFILE, prog="python -m loushang.coding.cli", leading_positionals="messages",
    )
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
