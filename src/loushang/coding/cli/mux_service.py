"""Coding inputs for the installed AppHost service commands."""

from __future__ import annotations

import argparse
import sys as sys

from loushang.apphost.integrations._foreground_launch import (
    run_installed_local_mux_service,
)


def _load_control():
    from loushang.coding.hosted.managed.service import (
        ServiceControlError,
        control_managed_service,
    )

    return control_managed_service, ServiceControlError


def _stream_logs(**streams):
    from .lmux_command import ManagedMuxCommand

    return ManagedMuxCommand.run_local_service_logs(**streams)


def run_command(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    from . import _installed_web

    return run_installed_local_mux_service(
        parser, args, command_name="loushang-mux",
        load_control=_load_control, find_web=_installed_web.executable, stream_logs=_stream_logs,
    )
