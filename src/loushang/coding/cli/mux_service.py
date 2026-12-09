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
        from .lmux_command import ManagedMuxCommand

        return ManagedMuxCommand.run_local_service_logs(stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)
    print("loushang-mux service: logs_unavailable", file=sys.stderr)
    return 1


def control_local(operation: str, expected: str | None, *, as_json: bool) -> int:
    from loushang.apphost.managed.coordinator import control_installed_web_service
    from loushang.coding.hosted.managed.service import (
        ServiceControlError,
        control_managed_service,
    )

    from . import _installed_web

    binary = _installed_web.executable()
    async def control(action: str, instance: str | None) -> dict[str, object]:
        if binary is None:
            return await control_managed_service(action, instance)
        return await control_installed_web_service(
            control_managed_service, binary, action, instance,
            instance_changed=ServiceControlError,
        )

    return run_local_mux_service_control(
        operation, expected, as_json=as_json, platform=sys.platform,
        command_name="loushang-mux", control=control,
        service_error=ServiceControlError,
        render=_render_status if binary is not None and not as_json else None,
    )


def _render_status(reply: dict[str, object]) -> None:
    web = reply.get("web")
    print(reply["state"])
    if isinstance(web, dict):
        details = web.get("errorCode") or web.get("url")
        print(f"Web: {web['state']}" + (f" ({details})" if details else ""))
