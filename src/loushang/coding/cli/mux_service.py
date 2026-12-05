"""Coding AppHost commands and optional foreground readiness."""

from __future__ import annotations

import argparse
import os
import sys

from loushang.apphost.integrations._foreground_launch import (
    add_local_mux_service_arguments,
    admit_local_mux_notification,
    run_local_mux_service_control,
    run_local_mux_service_entry,
    take_systemd_notification_socket,
)


def register_arguments(
    commands: argparse._SubParsersAction[argparse.ArgumentParser],
    foreground: argparse.ArgumentParser,
) -> None:
    add_local_mux_service_arguments(commands, foreground)


def _take_systemd_socket() -> str | None:
    return take_systemd_notification_socket(os.environ, platform=sys.platform)


def foreground_notification_socket(
    parser: argparse.ArgumentParser, args: argparse.Namespace
) -> str | None:
    return admit_local_mux_notification(
        parser, args, platform=sys.platform, take_socket=_take_systemd_socket,
    )


def run_command(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    return run_local_mux_service_entry(
        parser, args, logs=_logs,
        control=lambda operation, instance, as_json: control_local(operation, instance, as_json=as_json),
    )


def _logs() -> int:
    if sys.platform in {"linux", "darwin"}:
        from loushang.apphost.managed.contracts import ManagedServiceKeyV1
        from loushang.apphost.managed.defaults import resolve_managed_defaults
        from loushang.coding.cli.lmux import main

        namespace = resolve_managed_defaults().namespace
        service = ManagedServiceKeyV1("coding", namespace.platform_home)
        return main(["logs", "--server", service.service_id])
    print("loushang-mux service: logs_unavailable", file=sys.stderr)
    return 1


def control_local(operation: str, expected: str | None, *, as_json: bool) -> int:
    from loushang.coding.hosted.managed.service import (
        ServiceControlError,
        control_managed_service,
    )

    return run_local_mux_service_control(
        operation, expected, as_json=as_json, platform=sys.platform,
        command_name="loushang-mux", control=control_managed_service,
        service_error=ServiceControlError,
    )
