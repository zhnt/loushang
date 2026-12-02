"""Explicit local Mux commands and Linux user service control."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from functools import partial
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from loushang.apphost.integrations._foreground_client_control import _MuxScopes
    from loushang.apphost.managed.connection import ManagedConnectionLeaseV1
    from loushang.appserver.local import LocalAppClientConnectionV1
    from loushang.appserver.protocol import MuxSelectorV1
    from loushang.harnesstui.mux.shell import HostedMuxShellV1

from loushang.apphost.integrations._foreground_client_control import (
    _LocalMuxClientCommand,
    _LocalMuxPresentation,
    emit_local_mux_value,
)
from loushang.apphost.integrations._foreground_launch import (
    add_local_mux_arguments,
    require_local_mux_arguments,
    resolve_foreground_launch_arguments,
)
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


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.action == "service":
        return mux_service.run_command(parser, args)
    output = sys.stdout
    require_local_mux_arguments(parser, args, stdin=sys.stdin, stdout=output)
    try:
        root = args.connection_root.expanduser().resolve()
        if args.action == "serve":
            from loushang.apphost.managed.systemd import (
                run_systemd_foreground_application,
            )

            notify_socket = mux_service.foreground_notification_socket(parser, args)
            # Management/help paths do not import the real Product/model bootstrap.
            from ..hosted.bootstrap import CodingHostedLaunchV1
            from ..hosted.local import CodingLocalCommandV1, CodingLocalLaunchV1

            launch = CodingLocalLaunchV1(
                CodingHostedLaunchV1(*resolve_foreground_launch_arguments(args)),
                root,
                args.endpoint,
                session_discovery=args.session_discovery,
            )
            if args.describe:
                emit_local_mux_value(launch.describe(), output)
                return 0
            command = CodingLocalCommandV1(launch)

            def ready() -> None:
                emit_local_mux_value({"status": "ready", **launch.describe()}, output)

            return _execute(
                partial(run_systemd_foreground_application, command, notify_socket, ready),
                lambda: command.cleanup_pending,
            )
        client: _LocalMuxClientCommand[HostedMuxShellV1] = _LocalMuxClientCommand(
            root,
            args.endpoint,
            args.action,
            getattr(args, "name", None),
            output,
            product_id="coding",
        )
    except (ValueError, OSError):
        parser.error("invalid local command configuration")
    except Exception:
        print("local_configuration_unavailable", file=sys.stderr)
        return 1
    return _execute(
        partial(client.run, _load_mux_presentation),
        lambda: client.cleanup_pending,
    )


if __name__ == "__main__":
    raise SystemExit(main())
