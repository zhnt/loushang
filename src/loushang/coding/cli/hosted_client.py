"""Explicit installed foreground TUI; no background or default-route activation."""

from __future__ import annotations

import os as os
import time
from collections.abc import Sequence
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from loushang.apphost.integrations._coding_stdio_launch import CodingHostedLaunchV1
    from loushang.apphost.integrations._foreground_client_control import (
        _Command,
        _ForegroundClientControl,
    )
    from loushang.apphost.launcher import HostedForegroundClientV1
    from loushang.harnesstui.mux.shell import HostedMuxShellV1


def _build_command(
    launch: CodingHostedLaunchV1, mux_name: str, started_at: float,
) -> _ForegroundClientControl[HostedMuxShellV1]:
    from loushang.apphost.integrations._foreground_client_control import (
        _ForegroundClientControl,
    )

    def bind_presentation(owner: HostedForegroundClientV1):
        from loushang.harnesstui.mux.launch import (
            bind_foreground_terminal_presentation,
        )

        return bind_foreground_terminal_presentation(
            owner, product_id="coding", read_launch_scopes=lambda: launch.scopes,
        )

    return _ForegroundClientControl.for_launch(
        launch, module="loushang.coding.cli.hosted", mux_name=mux_name, started_at=started_at,
        bind_presentation=bind_presentation,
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
        self._control = _build_command(launch, mux_name, started_at)

    @property
    def cleanup_pending(self) -> bool:
        return self._control.cleanup_pending

    @property
    def process_cleanup_pending(self) -> bool:
        return self._control.process_cleanup_pending

    async def run(self, *, stdin: TextIO, stdout: TextIO) -> int:
        return await self._control.run(stdin=stdin, stdout=stdout)

    async def close(self, *, retry_timeout: float | None = None) -> None:
        await self._control.close(retry_timeout=retry_timeout)


def _execute(command: _Command, output: TextIO) -> int:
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
        from loushang.apphost.integrations import _coding_stdio_launch

        return _coding_stdio_launch.CodingHostedLaunchV1

    return run_foreground_terminal_entry(
        argv, program="loushang-hosted-tui",
        description="Explicit foreground Coding TUI; exit ends its application, never backgrounds it.",
        default_application_id="coding.default", started_at=started_at,
        load_launch=load_launch,
        build_command=_build_command,
        run_command=_execute,
    )


if __name__ == "__main__":
    raise SystemExit(main())
