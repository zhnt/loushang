"""Argparse adapter for :mod:`loushang.harness.cli` profiles."""

from __future__ import annotations

import sys
from argparse import ArgumentParser, Namespace, RawTextHelpFormatter
from collections.abc import Awaitable, Callable, Mapping, Sequence
from copy import copy
from typing import Any, Never, TextIO, TypeAlias, cast

from loushang.harness.cli.profile import CliProfile
from loushang.harness.cli.types import (
    UNSET,
    CliArgumentSpec,
    CliInvocation,
    CliProfileError,
)


class CliCommandUsageError(ValueError):
    def __init__(self, message: str, *, usage: str) -> None:
        super().__init__(message)
        self.usage = usage


class RaisingArgumentParser(ArgumentParser):
    """Report usage through a command's existing error type."""

    usage_error_type: type[CliCommandUsageError] = CliCommandUsageError

    def error(self, message: str) -> Never:
        raise self.usage_error_type(message, usage=self.format_usage())

    def add_help_option(self) -> None:
        self.add_argument("--help", "-h", action="store_true", dest="help")

    def add_report_subcommands(
        self, names: Sequence[str], *, dest: str = "command",
    ) -> dict[str, RaisingArgumentParser]:
        """Register report commands with the same non-exiting help and output options."""
        subparsers = self.add_subparsers(dest=dest)
        commands = {}
        for name in names:
            command = subparsers.add_parser(name, add_help=False)
            command.add_help_option()
            add_text_json_output(command)
            commands[name] = command
        return commands

    def parse_subcommand(
        self,
        argv: Sequence[str],
        *,
        stdout: TextIO,
        stderr: TextIO,
        command_fields: tuple[str, ...] = ("command",),
    ) -> Namespace | int:
        """Return a selected command or the exit status for usage and help."""
        try:
            namespace = self.parse_args(list(argv))
        except self.usage_error_type as error:
            return write_usage_error(stderr, error)
        if namespace.help or any(
            getattr(namespace, field) is None for field in command_fields
        ):
            stdout.write(self.format_help())
            return 0
        return namespace

def command_usage_parser(
    *, program: str, description: str, usage_error: type[CliCommandUsageError],
) -> RaisingArgumentParser:
    """Construct a parser whose subcommands use the same usage error contract."""
    class CommandParser(RaisingArgumentParser):
        usage_error_type = usage_error

    return CommandParser(prog=program, add_help=False, description=description)


def add_text_json_output(parser: ArgumentParser) -> None:
    parser.add_argument(
        "--format", choices=("text", "json"), default="text", dest="output_format"
    )


def write_usage_error(stderr: TextIO, error: CliCommandUsageError) -> int:
    stderr.write(error.usage)
    stderr.write(f"Error: {error}\n")
    return 2


def extract_root_command(
    argv: Sequence[str], *families: str, append_cwd: bool = False
) -> tuple[str, ...] | None:
    """Remove an exact command name and preserve its optional leading cwd."""
    values = tuple(argv)
    if values and values[0] in families:
        return values[1:]
    if len(values) >= 3 and values[0] == "--cwd":
        cwd, command = values[:2], values[2:]
    elif len(values) >= 2 and values[0].startswith("--cwd="):
        cwd, command = values[:1], values[1:]
    else:
        return None
    if command[0] not in families:
        return None
    return (*command[1:], *cwd) if append_cwd else (*cwd, *command[1:])


RootCommandRoute: TypeAlias = tuple[
    Callable[[tuple[str, ...]], tuple[str, ...] | None],
    Callable[..., Awaitable[int]],
    bool,
    Mapping[str, object],
]


async def dispatch_root_command(
    argv: tuple[str, ...],
    routes: Sequence[RootCommandRoute],
    *,
    stdout: TextIO,
    stderr: TextIO,
    stdin: TextIO | None = None,
    defer: Callable[[tuple[str, ...]], bool] | None = None,
    **shared_options: object,
) -> int | None:
    """Run the first matching standalone command before host initialization."""
    for extract, run, use_stdin, options in routes:
        selected = extract(argv)
        if selected is not None:
            if defer is not None and defer(argv):
                return None
            streams = {"stdin": stdin or sys.stdin} if use_stdin else {}
            return await run(
                selected, stdout=stdout, stderr=stderr, **streams, **shared_options, **options,
            )
    return None


def bind_early_root_command(
    extract: Callable[[tuple[str, ...]], tuple[str, ...] | None],
    run: Callable[..., Awaitable[int]],
    *,
    removed_option: Callable[[tuple[str, ...]], str | None],
    management_requested: Callable[[tuple[str, ...]], bool],
) -> Callable[..., Awaitable[int | None]]:
    """Run an exact command early when CLI preflight has no prior claim."""
    async def dispatch(argv: tuple[str, ...], *, stdout: TextIO, stderr: TextIO) -> int | None:
        return await dispatch_root_command(
            argv, ((extract, run, False, {}),), stdout=stdout, stderr=stderr,
            defer=lambda values: (
                removed_option(values) is not None
                or package_mutation_option_requested(values)
                or management_requested(values)
            ),
        )

    return dispatch


def root_option_requested(
    argv: Sequence[str], profile: CliProfile, options: Sequence[str]
) -> bool:
    """Find explicit root options before the positional delimiter."""
    value_flags = {
        flag
        for spec in profile.root_arguments
        if spec.action in {"store", "append"}
        for flag in spec.flags
    }
    tokens = iter(argv)
    for token in tokens:
        if token == "--":
            break
        option, equals, _ = token.partition("=")
        if option in options:
            return True
        if not equals and option in value_flags:
            next(tokens, None)
    return False


def package_mutation_option_requested(argv: tuple[str, ...]) -> bool:
    """Detect Wheel mutation arguments for the raw preflight route."""
    return any(
        argument.partition("=")[0]
        in {"--install-package", "--update-package", "--uninstall-package"}
        for argument in argv
    )


def removed_root_option(
    argv: Sequence[str], removed: frozenset[str], *, attached_short: str,
) -> str | None:
    """Find the first removed option or its attached short form before the delimiter."""
    for value in argv:
        if value == "--":
            return None
        option = value.split("=", 1)[0]
        if option in removed:
            return option
        if (
            attached_short and value.startswith(attached_short)
            and not value.startswith("--") and value != attached_short
        ):
            return attached_short
    return None


def set_inactive_argument_defaults(
    parser: ArgumentParser, arguments: Sequence[CliArgumentSpec],
) -> None:
    """Keep projected values for options omitted from an application profile."""
    action_defaults = {"store_true": False, "store_false": True}
    parser.set_defaults(
        **{
            spec.dest: (
                action_defaults.get(spec.action) if spec.default is UNSET else copy(spec.default)
            )
            for spec in arguments
        }
    )


def build_parser(
    profile: CliProfile,
    *,
    prog: str = "loushang",
    command_id: str | None = None,
    add_help: bool = False,
    leading_positionals: str | None = None,
    private_options: Sequence[CliArgumentSpec] = (),
    inactive_options: Sequence[CliArgumentSpec] = (),
) -> ArgumentParser:
    """Build a standard argparse parser from a profile.

    The parser is an implementation detail; Products should consume the
    ownership-separated :class:`CliInvocation` returned by ``parse_args``.
    """

    parser = ArgumentParser(
        prog=prog,
        add_help=add_help,
        formatter_class=RawTextHelpFormatter,
    )
    if leading_positionals is not None:
        parser.add_argument(leading_positionals, nargs="*")
    arguments = list(profile.root_arguments)
    command = profile.command(command_id) if command_id else None
    if command_id and command is None:
        raise CliProfileError(f"unknown CLI command: {command_id!r}")
    if command is not None:
        arguments.extend(command.arguments)
    register_profile_arguments(parser, (*arguments, *private_options))
    if inactive_options:
        set_inactive_argument_defaults(parser, inactive_options)
    if leading_positionals is None:
        parser.add_argument("__positionals", nargs="*")
    return parser


def register_profile_arguments(
    parser: ArgumentParser,
    profile_or_arguments: CliProfile | Sequence[CliArgumentSpec],
    *,
    command_id: str | None = None,
) -> None:
    """Register profile options on an existing application parser.

    This is the incremental migration hook for Products that still have
    product-specific positional or legacy options in their parser.  It adds
    only the declared profile arguments and never creates a second parser.
    """

    if isinstance(profile_or_arguments, CliProfile):
        arguments = list(profile_or_arguments.root_arguments)
        command = profile_or_arguments.command(command_id) if command_id else None
        if command_id and command is None:
            raise CliProfileError(f"unknown CLI command: {command_id!r}")
        if command is not None:
            arguments.extend(command.arguments)
    else:
        arguments = list(profile_or_arguments)
    add_argument = cast(Callable[..., Any], parser.add_argument)
    for spec in arguments:
        add_argument(*spec.flags, **spec.argparse_kwargs())


def parse_args(
    argv: Sequence[str],
    profile: CliProfile,
    *,
    prog: str = "loushang",
    allow_unknown: bool = False,
) -> CliInvocation:
    """Parse argv and split standard/product values by profile ownership."""

    values = list(argv)
    command_id: str | None = None
    command = None
    if values and not values[0].startswith("-"):
        command = profile.command(values[0])
        if command is not None:
            command_id = command.command_id
            values = values[1:]
    parser = build_parser(profile, prog=prog, command_id=command_id)
    if allow_unknown:
        namespace, unknown = parser.parse_known_args(values)
    else:
        namespace = parser.parse_args(values)
        unknown = []
    specs = list(profile.root_arguments)
    if command is not None:
        specs.extend(command.arguments)
    positionals = tuple(vars(namespace).pop("__positionals", ()))
    standard, product = partition_argument_values(namespace, specs)
    return CliInvocation(
        command_id=command_id,
        standard_values=standard,
        product_values=product,
        positionals=positionals,
        unknown=tuple(unknown),
    )


def partition_argument_values(
    namespace: Namespace,
    specs: Sequence[CliArgumentSpec],
) -> tuple[dict[str, object], dict[str, object]]:
    """Project declared values by ownership without consuming the namespace."""
    standard_dests = {spec.dest for spec in specs if spec.owner == "standard"}
    product_dests = {spec.dest for spec in specs if spec.owner == "product"}
    parsed = vars(namespace)
    return (
        {key: parsed[key] for key in standard_dests if key in parsed},
        {key: parsed[key] for key in product_dests if key in parsed},
    )


def format_agent_cli_help(
    base_help: str,
    *,
    extension_flags: Mapping[str, object] | None = None,
) -> str:
    """Append the standard Agent CLI output and extension flag guidance."""

    text = base_help.rstrip()
    if text.startswith("usage:"):
        text = "Usage:" + text[len("usage:") :]
    if extension_flags:
        text += "\n\nExtension flags:"
        for flag_name in sorted(extension_flags):
            flag = extension_flags[flag_name]
            flag_type = getattr(flag, "type", "string")
            line = f"\n  --{flag_name} [{flag_type}]"
            description = getattr(flag, "description", None)
            if description:
                line += f": {description}"
            default = getattr(flag, "default", None)
            if default is not None:
                line += f" (default={default!r})"
            text += line
    return (
        text + "\n\n"
        "Output formats:\n"
        "  --list-models-format text|json controls --list-models output.\n"
        "  --list-sessions-format tsv|json controls --list-sessions output; "
        "--all-sessions searches across session dirs.\n"
        "  --list-commands-format tsv|json controls --list-commands output.\n"
        "  --list-skills-format tsv|json|report-json controls --list-skills output.\n"
        "  --list-plugins-format tsv|json controls --list-plugins output.\n"
        "  --list-packages-format text|tsv|json controls --list-packages output.\n"
        "  --enable-skill/--disable-skill persist project skill toggles.\n"
        "  --add-plugin-source/--remove-plugin-source persist project plugin "
        "sources.\n"
        "  --enable-plugin/--disable-plugin persist project plugin toggles.\n"
        "  --command-result-format raw|json controls --command result output.\n"
        "  --export-format bundle|html|jsonl controls exported session file type.\n"
        "  --export-result-format text|json controls --export CLI result output.\n"
        "  diag export --output PATH writes a diagnostics bundle without starting "
        "a model session.\n"
        "  storage paths|status|clean|migrate manages machine-local resources "
        "without starting a model session; clean and migrate preview unless "
        "--apply is passed.\n"
        "\n\n"
        "Note:\n"
        "  Extensions can register additional flags. For extension-specific help, "
        "run\n"
        "  the extension docs or check extension output directly.\n"
    )


__all__ = [
    "build_parser",
    "format_agent_cli_help",
    "parse_args",
    "register_profile_arguments",
]
