"""CLI operations for retained workspaces owned by the Harness Git manager."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Literal, TextIO

from loushang.harness.cli.parser import (
    RaisingArgumentParser,
    write_usage_error,
)
from loushang.harness.workspace import (
    GitWorkspaceError,
    GitWorkspaceManager,
    GitWorkspaceRecord,
)

WorkspaceOutputFormat = Literal["text", "json"]
GitWorkspaceManagerFactory = Callable[..., GitWorkspaceManager]


async def run_git_workspace_command(
    argv: Sequence[str],
    *,
    stdin: TextIO,
    stdout: TextIO,
    stderr: TextIO,
    parser: RaisingArgumentParser,
    manager_factory: GitWorkspaceManagerFactory,
    cwd: str | Path | None = None,
) -> int:
    """Review or explicitly act on workspaces without constructing a Session."""
    _register_workspace_arguments(parser)
    try:
        namespace = parser.parse_args(list(argv))
    except parser.usage_error_type as error:
        return write_usage_error(stderr, error)
    if namespace.help or namespace.command is None:
        stdout.write(parser.format_help())
        return 0
    if namespace.command != "list" and not namespace.workspace_ref:
        stderr.write(parser.format_usage())
        stderr.write(f"Error: {namespace.command} requires WORKSPACE_REF\n")
        return 2
    project_root = Path(namespace.cwd or cwd or Path.cwd()).expanduser().resolve()
    try:
        manager = manager_factory(cwd=project_root)
        await manager.reconcile()
        if namespace.command == "list":
            _write_records(
                stdout,
                manager.list_records(),
                output_format=namespace.output_format,
            )
            return 0
        record = manager.get(namespace.workspace_ref)
        if namespace.command == "show":
            _write_record(stdout, record, output_format=namespace.output_format)
            return 0
        if namespace.command == "diff":
            patch = manager.artifact_diff(record.workspace_ref)
            stdout.write(patch)
            if not patch.endswith("\n"):
                stdout.write("\n")
            return 0
        if namespace.command == "apply":
            plan = await manager.plan_apply_workspace(
                record.workspace_ref,
                target=project_root,
            )
            if not namespace.yes and not (
                _is_interactive(stdin)
                and _confirm(
                    stdin, stdout,
                    f"Apply {plan.artifact_ref} touching {len(plan.touched_paths)} path(s)?",
                )
            ):
                stderr.write("Error: apply was not confirmed; pass --yes to approve it.\n")
                return 2
            result = await manager.apply(plan)
            stdout.write(
                f"Applied {result.artifact_ref} to {plan.target_path}\n"
            )
            return 0
        if namespace.command == "discard":
            if not namespace.yes and not (
                _is_interactive(stdin)
                and _confirm(stdin, stdout, f"Discard live workspace {record.path}?")
            ):
                stderr.write(
                    "Error: discard was not confirmed; pass --yes to approve it.\n"
                )
                return 2
            discarded = await manager.discard(record.workspace_ref)
            stdout.write(f"Discarded {discarded.workspace_ref}\n")
            return 0
        raise AssertionError(f"unknown workspace command: {namespace.command}")
    except (GitWorkspaceError, OSError, ValueError) as error:
        stderr.write(f"Error: {error}\n")
        return 1


def _register_workspace_arguments(parser: RaisingArgumentParser) -> None:
    parser.add_argument("--help", "-h", action="store_true", dest="help")
    parser.add_argument("--cwd")
    subparsers = parser.add_subparsers(dest="command")

    list_parser = subparsers.add_parser("list", add_help=False)
    list_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        dest="output_format",
    )
    list_parser.add_argument("--help", "-h", action="store_true", dest="help")

    for command in ("show", "diff", "apply", "discard"):
        command_parser = subparsers.add_parser(command, add_help=False)
        command_parser.add_argument("workspace_ref", nargs="?")
        command_parser.add_argument("--help", "-h", action="store_true", dest="help")
        if command == "show":
            command_parser.add_argument(
                "--format",
                choices=("text", "json"),
                default="text",
                dest="output_format",
            )
        if command in {"apply", "discard"}:
            command_parser.add_argument("--yes", action="store_true")


def _write_records(
    stdout: TextIO,
    records: tuple[GitWorkspaceRecord, ...],
    *,
    output_format: WorkspaceOutputFormat,
) -> None:
    if output_format == "json":
        stdout.write(json.dumps([asdict(record) for record in records], indent=2))
        stdout.write("\n")
        return
    if not records:
        stdout.write("No Git workspace records for this repository.\n")
        return
    stdout.write("STATUS\tWORKSPACE\tARTIFACTS\tPATH\n")
    for record in records:
        stdout.write(
            f"{record.status}\t{record.workspace_ref}\t"
            f"{len(record.artifact_refs)}\t{record.path}\n"
        )


def _write_record(
    stdout: TextIO,
    record: GitWorkspaceRecord,
    *,
    output_format: WorkspaceOutputFormat,
) -> None:
    value = asdict(record)
    if output_format == "json":
        stdout.write(json.dumps(value, indent=2))
        stdout.write("\n")
        return
    for key, item in value.items():
        if isinstance(item, tuple):
            rendered = ", ".join(str(part) for part in item) or "-"
        else:
            rendered = str(item)
        stdout.write(f"{key}: {rendered}\n")


def _is_interactive(stdin: TextIO) -> bool:
    return getattr(stdin, "isatty", lambda: False)()


def _confirm(stdin: TextIO, stdout: TextIO, prompt: str) -> bool:
    stdout.write(f"{prompt} [y/N] ")
    stdout.flush()
    return stdin.readline().strip().lower() in {"y", "yes"}
