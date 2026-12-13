"""Parse and report an explicit, Product-bound AppHost canary command."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path
from typing import Literal, Protocol, TextIO, cast

from loushang.harness.cli.parser import (
    CliCommandUsageError,
    RaisingArgumentParser,
    command_usage_parser,
    extract_root_command,
)

AppHostCanaryCliOperation = Literal["status", "run", "rollback", "enable"]


class AppHostCanaryCliResult(Protocol):
    @property
    def succeeded(self) -> bool: ...

    def to_dict(self) -> dict[str, object]: ...


AppHostCanaryCliRunner = Callable[..., Awaitable[AppHostCanaryCliResult]]


def extract_apphost_argv(argv: Sequence[str]) -> tuple[str, ...] | None:
    return extract_root_command(argv, "apphost")


async def run_apphost_canary_command(
    argv: Sequence[str],
    *,
    stdout: TextIO,
    stderr: TextIO,
    cwd: str | Path | None = None,
    canary_runner: AppHostCanaryCliRunner | None = None,
    load_installed_runner: Callable[[], AppHostCanaryCliRunner],
    usage_error: type[CliCommandUsageError],
    program: str,
    product_label: str,
    failed: str,
) -> int:
    """Parse one explicit canary operation before normal Product bootstrap."""

    namespace = _parser(program, product_label, usage_error).parse_subcommand(
        argv, stdout=stdout, stderr=stderr, command_fields=("family", "operation")
    )
    if isinstance(namespace, int):
        return namespace

    project_root = (
        Path(namespace.action_cwd or namespace.root_cwd or cwd or Path.cwd())
        .expanduser()
        .resolve()
    )
    if not project_root.is_dir():
        stderr.write("Error: apphost canary cwd is not a directory\n")
        return 2
    operation = cast(AppHostCanaryCliOperation, namespace.operation)
    try:
        selected_runner = canary_runner or load_installed_runner()
        report = await selected_runner(operation=operation, cwd=project_root)
        value = report.to_dict()
    except asyncio.CancelledError:
        raise
    except Exception:
        stderr.write(f"Error: {failed}\n")
        return 1
    if namespace.output_format == "json":
        stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":")))
        stdout.write("\n")
    else:
        _write_text(stdout, value)
    return 0 if report.succeeded else 1


def _parser(
    program: str, product_label: str, usage_error: type[CliCommandUsageError],
) -> RaisingArgumentParser:
    parser = command_usage_parser(
        program=program,
        usage_error=usage_error,
        description=f"Operate the explicit, default-dark {product_label} AppHost canary.",
    )
    parser.add_help_option()
    parser.add_argument("--cwd", dest="root_cwd")
    families = parser.add_subparsers(dest="family")
    canary = families.add_parser("canary", add_help=False)
    canary.add_help_option()
    operations = canary.add_report_subcommands(
        ("status", "run", "rollback", "enable"), dest="operation",
    )
    for command in operations.values():
        command.add_argument("--cwd", dest="action_cwd")
    return parser


def _write_text(stdout: TextIO, value: dict[str, object]) -> None:
    stdout.write(f"Operation: {value['operation']}\n")
    stdout.write(f"State: {value['state']}\n")
    stdout.write(f"Code: {value['code']}\n")
    stdout.write(f"Selection generation: {value['selectionGeneration']}\n")
    if value.get("hostingBackendId") is not None:
        stdout.write(f"Hosting backend: {value['hostingBackendId']}\n")
    transitions = value.get("hostingTransitions")
    if isinstance(transitions, list) and transitions:
        stdout.write(f"Hosting transitions: {', '.join(map(str, transitions))}\n")
    for label, key in (
        ("Receipt fingerprint", "receiptFingerprint"),
        ("Attempt fingerprint", "attemptFingerprint"),
    ):
        if value.get(key) is not None:
            stdout.write(f"{label}: {value[key]}\n")
