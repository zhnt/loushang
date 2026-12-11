"""Coding CLI grammar adapter over the standard Agent-product values."""

from __future__ import annotations

from argparse import ArgumentParser, Namespace
from collections.abc import Mapping
from dataclasses import dataclass
from functools import partial
from typing import Literal, TypeAlias

from loushang.coding.cli.profile import (
    CODING_CLI_PROFILE,
    CODING_PRIVATE_CLI_OPTIONS,
    REMOVED_LEGACY_RESOURCE_ARGUMENTS,
)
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
_REMOVED_LEGACY_RESOURCE_OPTIONS = frozenset(
    flag for argument in REMOVED_LEGACY_RESOURCE_ARGUMENTS for flag in argument.flags
) | {"--resource-authority-mode"}


@dataclass(frozen=True)
class CliArgs(AgentCliOperationArgs):
    """Standard operation arguments with Coding's invocation Profile."""

    agent_invocation_profile: AgentInvocationProfile | None


CliArgs.__annotations__ = {**AgentCliOperationArgs.__annotations__, **CliArgs.__annotations__}


def build_parser() -> ArgumentParser:
    return _BUILD_PARSER()


def help_text() -> str:
    return _BUILD_PARSER().format_help()


def removed_legacy_resource_option(
    argv: list[str] | tuple[str, ...],
) -> str | None:
    """Return the first removed raw Resource option before ``--``."""

    return removed_root_option(argv, _REMOVED_LEGACY_RESOURCE_OPTIONS, attached_short="-e")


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
        parser=_BUILD_PARSER(),
        profile=CODING_CLI_PROFILE,
        extension_flags=extension_flags,
        extra_reserved_names=_PRIVATE_OPTION_NAMES,
        allow_unknown=allow_unknown,
        rewrite_argv=rewrite_method_subcommands,
        project_product=_project_product_args,
        make_args=CliArgs,
    )


def _project_product_args(namespace: Namespace, values: dict[str, object]) -> None:
    del values["capability"]
    values["capability_modes"] = tuple(namespace.capability)
    values["agent_invocation_profile"] = namespace.agent_invocation_profile


_BUILD_PARSER = partial(
    build_profile_parser, CODING_CLI_PROFILE,
    prog="python -m loushang.coding.cli", leading_positionals="messages",
    private_options=CODING_PRIVATE_CLI_OPTIONS,
    inactive_options=REMOVED_LEGACY_RESOURCE_ARGUMENTS,
)
_PRIVATE_OPTION_NAMES = frozenset(
    flag.lstrip("-") for option in CODING_PRIVATE_CLI_OPTIONS for flag in option.flags
)


__all__ = [
    "CliArgs",
    "ExtensionFlag",
    "build_parser",
    "help_text",
    "parse_args",
]
