"""Explicit local Mux commands and Linux user service control."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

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
    from loushang.harnesstui.conversation.theme import terminal_transcript_theme
    from loushang.harnesstui.mux.shell import HostedMuxShellV1

    def bind(
        connection: LocalAppClientConnectionV1 | ManagedConnectionLeaseV1,
        selector: MuxSelectorV1,
        scopes: _MuxScopes,
    ) -> HostedMuxShellV1:
        return HostedMuxShellV1(
            connection.client,
            selector=selector,
            product_id="coding",
            scopes=scopes,
            discovery_client=connection.discovery_client,
            execution_client=connection.execution_client,
            transcript_theme=terminal_transcript_theme(),
        )

    return bind


def _load_mux_presentation() -> _LocalMuxPresentation[HostedMuxShellV1]:
    bind = _bind_coding_mux_shell()
    from loushang.harnesstui.mux.terminal import run_hosted_mux_shell

    async def run(shell: HostedMuxShellV1, output: TextIO) -> int:
        return await run_hosted_mux_shell(shell, stdin=sys.stdin, stdout=output)

    return bind, run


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
    from ..hosted.bootstrap import CodingHostedLaunchV1
    from ..hosted.local import CodingLocalCommandV1, CodingLocalLaunchV1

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
