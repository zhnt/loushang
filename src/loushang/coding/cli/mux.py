"""Explicit local Mux commands and Linux user service control."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.apphost.integrations._foreground_client_control import _MuxScopes
    from loushang.apphost.local_application import _LocalApplicationStartup
    from loushang.apphost.managed.connection import ManagedConnectionLeaseV1
    from loushang.appserver.local import LocalAppClientConnectionV1
    from loushang.appserver.protocol import MuxSelectorV1
    from loushang.harnesstui.mux.shell import HostedMuxShellV1

from loushang.apphost.integrations._foreground_client_control import (
    _LocalMuxPresentation,
    run_local_mux_entry,
)
from loushang.apphost.integrations._foreground_launch import add_local_mux_arguments
from loushang.apphost.integrations._foreground_process import (
    run_local_mux_process as _execute,
)

from . import mux_service


def _bind_coding_mux_shell() -> Callable[
    [LocalAppClientConnectionV1 | ManagedConnectionLeaseV1, MuxSelectorV1, _MuxScopes],
    HostedMuxShellV1,
]:
    from loushang.harnesstui.mux.shell import bind_mux_connection_shell

    return bind_mux_connection_shell(product_id="coding")


def _load_mux_presentation() -> _LocalMuxPresentation[HostedMuxShellV1]:
    bind = _bind_coding_mux_shell()
    from loushang.harnesstui.mux.terminal import run_local_mux_terminal

    return bind, run_local_mux_terminal


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="loushang-mux",
        description="Explicit local Coding workspace management and interactive attach.",
    )
    commands, serve = add_local_mux_arguments(parser, default_application_id="coding.default")
    mux_service.register_arguments(commands, serve)
    return parser


def _prepare_foreground(
    resolve_launch: Callable[[], tuple[Path, Path, str, Path, Path]],
    root: Path,
    endpoint: str,
    session_discovery: bool,
) -> tuple[Callable[[], dict[str, object]], Callable[[], _LocalApplicationStartup]]:
    from loushang.apphost.integrations._coding_launch import (
        CodingHostedLaunchV1,
        CodingLocalLaunchV1,
    )

    from ..hosted.local import CodingLocalCommandV1

    launch = CodingLocalLaunchV1(
        CodingHostedLaunchV1(*resolve_launch()), root, endpoint,
        session_discovery=session_discovery,
    )
    return launch.describe, lambda: CodingLocalCommandV1(launch)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    return run_local_mux_entry(
        parser, parser.parse_args(argv), product_id="coding",
        run_service=mux_service.run_command,
        notification_socket=mux_service.foreground_notification_socket,
        prepare_foreground=_prepare_foreground,
        load_presentation=_load_mux_presentation,
        run_process=_execute,
    )


if __name__ == "__main__":
    raise SystemExit(main())
