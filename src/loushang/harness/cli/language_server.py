"""Read-only CLI reports for admitted language-server catalogs."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, TextIO, cast

from loushang.harness.cli.parser import CliCommandUsageError, command_usage_parser

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

    from loushang.harness.workspace.process.language_server_discovery import (
        LspAdmissionRecord,
    )


class _CatalogSnapshot(Protocol):
    @property
    def generation(self) -> str: ...
    @property
    def admitted_count(self) -> int: ...
    @property
    def records(self) -> tuple[LspAdmissionRecord, ...]: ...


class _LanguageServerReportDiscovery(Protocol):
    def current(self) -> _CatalogSnapshot: ...


class _BindReportDiscovery(Protocol):
    def __call__(
        self, *, workspace: Callable[[], str | Path], settings_manager: object | None,
        snapshot_config_paths: bool,
    ) -> _LanguageServerReportDiscovery: ...


async def run_language_server_report(
    argv: Sequence[str],
    *,
    stdin: TextIO,
    stdout: TextIO,
    stderr: TextIO,
    cwd: str | Path | None = None,
    services: object | None = None,
    build_services: Callable[[Path], object],
    read_mount_mode: Callable[[object | None, str], str],
    bind_discovery: _BindReportDiscovery,
    program: str,
    description: str,
    usage_error: type[CliCommandUsageError],
    capability: str,
    missing_message: str,
) -> int:
    """Inspect the selected catalog without starting a language server."""

    parser = command_usage_parser(program=program, description=description, usage_error=usage_error)
    parser.add_help_option()
    parser.add_argument("--cwd")
    parser.add_report_subcommands(("status", "doctor"))
    namespace = parser.parse_subcommand(argv, stdout=stdout, stderr=stderr)
    if isinstance(namespace, int):
        return namespace

    project_root = Path(namespace.cwd or cwd or Path.cwd()).expanduser().resolve()
    if not project_root.is_dir():
        stderr.write(f"Error: not a directory: {project_root}\n")
        return 2
    try:
        resolved_services = services or build_services(project_root)
        settings_manager = getattr(resolved_services, "settings_manager", None)
        mode = read_mount_mode(settings_manager, capability)
        snapshot = bind_discovery(
            workspace=lambda: project_root, settings_manager=settings_manager,
            snapshot_config_paths=True,
        ).current()
    except (OSError, UnicodeError, TypeError, ValueError) as error:
        stderr.write(f"Error: {error}\n")
        return 1

    if namespace.output_format == "json":
        _write_json(stdout, capability=capability, mode=mode, snapshot=snapshot)
    else:
        _write_text(
            stdout,
            capability=capability, mode=mode, snapshot=snapshot,
            missing_message=missing_message,
            doctor=namespace.command == "doctor",
        )
    if namespace.command == "doctor" and mode != "disabled":
        return 0 if _doctor_ready(snapshot) else 1
    return 0


def _write_json(
    stdout: TextIO,
    *,
    capability: str,
    mode: str,
    snapshot: _CatalogSnapshot,
) -> None:
    stdout.write(
        json.dumps(
            {
                "scope": "catalog",
                "capability": capability,
                "mount_mode": mode,
                "catalog_generation": snapshot.generation,
                "admitted_count": snapshot.admitted_count,
                "process_start_attempted": False,
                "servers": [asdict(cast("DataclassInstance", record)) for record in snapshot.records],
            },
            indent=2,
        )
    )
    stdout.write("\n")


def _write_text(
    stdout: TextIO,
    *,
    capability: str,
    mode: str,
    snapshot: _CatalogSnapshot,
    doctor: bool,
    missing_message: str,
) -> None:
    stdout.write("Scope: catalog (offline)\n")
    stdout.write(f"Capability: {capability} ({mode})\n")
    stdout.write(f"Catalog: {snapshot.generation}\n")
    stdout.write(f"Admitted servers: {snapshot.admitted_count}\n")
    stdout.write("Process start attempted: no\n")
    if snapshot.records:
        stdout.write("STATE\tSERVER\tSOURCE\tDETAIL\n")
        for record in snapshot.records:
            stdout.write(
                f"{record.state}\t{record.definition_id}\t{record.source}\t"
                f"{record.detail}\n"
            )
    if doctor:
        if mode == "disabled":
            stdout.write("Doctor: capability is disabled.\n")
        elif _doctor_ready(snapshot):
            stdout.write("Doctor: ready.\n")
        elif snapshot.admitted_count:
            stdout.write("Doctor: configuration errors require attention.\n")
        else:
            stdout.write(missing_message)


def _doctor_ready(snapshot: _CatalogSnapshot) -> bool:
    return snapshot.admitted_count > 0 and not any(
        record.state == "rejected" for record in snapshot.records
    )
