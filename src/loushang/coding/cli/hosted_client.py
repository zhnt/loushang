"""Explicit installed foreground TUI; no background or default-route activation."""

from __future__ import annotations

import os as os
import time
from collections.abc import Callable, Sequence
from functools import partial
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from loushang.apphost.integrations._foreground_client_control import (
        _ShellFactory,
        _TerminalRunner,
    )
    from loushang.apphost.launcher import HostedForegroundClientV1
    from loushang.appserver.client import AppServicePortV1, SessionDiscoveryPortV1
    from loushang.appserver.protocol import MuxSelectorV1, MuxSpaceV1
    from loushang.coding.hosted.bootstrap import CodingHostedLaunchV1
    from loushang.harnesstui.mux.shell import HostedMuxShellV1
    from loushang.hosting.contracts import ProcessLaunchRequest


def _launch_request(launch: CodingHostedLaunchV1) -> ProcessLaunchRequest:
    from loushang.apphost.integrations._foreground_launch import (
        build_foreground_stdio_child_launch,
    )

    return build_foreground_stdio_child_launch(
        module="loushang.coding.cli.hosted",
        arguments=(
            "--workspace", str(launch.workspace),
            "--application-root", str(launch.application_root),
            "--application-id", launch.application_id,
            "--cwd-sessions", str(launch.cwd_sessions),
            "--home-sessions", str(launch.home_sessions),
            "--session-discovery",
            "--session-execution",
        ),
        cwd=launch.workspace,
    )


class CodingHostedTuiCommandV1:
    """Product launch intent, prefix-task fence and one terminal settlement.

    The 30-second clock starts at main entry, not before Python imports this
    module's parent packages. No new launch/mux/terminal step is admitted after
    expiry; in-flight effects remain owned and reclaimed.
    """

    def __init__(
        self,
        launch: CodingHostedLaunchV1,
        *,
        mux_name: str = "main",
        started_at: float | None = None,
    ) -> None:
        started_at = time.monotonic() if started_at is None else started_at
        from loushang.apphost.integrations._foreground_launch import (
            require_foreground_startup_remaining,
        )

        require_foreground_startup_remaining(started_at, now=time.monotonic())
        from loushang.apphost.integrations._foreground_client_control import (
            _ForegroundClientControl,
        )

        def bind_shell(owner: HostedForegroundClientV1) -> Callable[
            [type[MuxSelectorV1]], _ShellFactory[HostedMuxShellV1]
        ]:
            # Keep terminal presentation admission after construction of the process owner.
            from loushang.harnesstui.mux.shell import HostedMuxShellV1  # noqa: F401

            return partial(_bind_shell_factory, launch, owner)

        self._control = _ForegroundClientControl.for_launch(
            partial(_launch_request, launch), mux_name=mux_name, started_at=started_at,
            bind_shell=bind_shell, bind_terminal=_bind_terminal_runner,
        )

    @property
    def cleanup_pending(self) -> bool:
        return self._control.cleanup_pending

    @property
    def process_cleanup_pending(self) -> bool:
        return self._control.process_cleanup_pending

    async def run(self, *, stdin: TextIO, stdout: TextIO) -> int:
        return await self._control.run(self, stdin=stdin, stdout=stdout)

    async def close(self, *, retry_timeout: float | None = None) -> None:
        await self._control.close(retry_timeout=retry_timeout)


def _bind_shell_factory(
    launch: CodingHostedLaunchV1,
    owner: HostedForegroundClientV1,
    selector_type: type[MuxSelectorV1],
) -> _ShellFactory[HostedMuxShellV1]:
    from loushang.harnesstui.conversation.theme import terminal_transcript_theme
    from loushang.harnesstui.mux.shell import HostedMuxShellV1

    def construct(
        client: AppServicePortV1,
        selected: MuxSpaceV1,
        discovery: SessionDiscoveryPortV1,
    ) -> HostedMuxShellV1:
        return HostedMuxShellV1(
            client,
            selector=selector_type(mux_space_id=selected.mux_space_id),
            product_id="coding",
            scopes=tuple((scope.scope, scope.fingerprint) for scope in launch.scopes),
            discovery_client=discovery,
            close_timeout=20,
            execution_client=owner.execution_client,
            exit_ends_application=True,
            transcript_theme=terminal_transcript_theme(),
        )

    return construct


def _bind_terminal_runner() -> _TerminalRunner[HostedMuxShellV1]:
    from loushang.harnesstui.mux.terminal import run_hosted_mux_shell

    return run_hosted_mux_shell


def _execute(command: CodingHostedTuiCommandV1, output: TextIO) -> int:
    from loushang.apphost.integrations._foreground_client_control import (
        execute_foreground_command,
    )

    return execute_foreground_command(command, output)


def main(argv: Sequence[str] | None = None) -> int:
    started_at = time.monotonic()
    from loushang.apphost.integrations._foreground_launch import (
        run_foreground_terminal_entry,
    )

    def load_launch() -> type[CodingHostedLaunchV1]:
        from loushang.coding.hosted.bootstrap import CodingHostedLaunchV1

        return CodingHostedLaunchV1

    return run_foreground_terminal_entry(
        argv, program="loushang-hosted-tui",
        description="Explicit foreground Coding TUI; exit ends its application, never backgrounds it.",
        default_application_id="coding.default", started_at=started_at,
        load_launch=load_launch,
        build_command=lambda launch, mux, started: CodingHostedTuiCommandV1(
            launch, mux_name=mux, started_at=started,
        ),
        run_command=_execute,
    )


if __name__ == "__main__":
    raise SystemExit(main())
