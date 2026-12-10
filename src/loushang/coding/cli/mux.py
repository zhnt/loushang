"""Explicit local Mux commands and Linux user service control."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.apphost.local_application import _LocalApplicationStartup
    from loushang.harnesstui.mux.shell import HostedMuxShellV1

from loushang.apphost.integrations._foreground_client_control import (
    _LocalMuxPresentation,
    build_local_mux_parser,
    run_local_mux_entry,
)
from loushang.apphost.integrations._foreground_process import (
    run_local_mux_process as _execute,  # noqa: F401 (installed evidence route)
)

from . import mux_service


def _load_mux_presentation() -> _LocalMuxPresentation[HostedMuxShellV1]:
    from loushang.harnesstui.mux.launch import bind_local_mux_presentation

    return bind_local_mux_presentation(product_id="coding")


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


_parser = partial(
    build_local_mux_parser,
    program="loushang-mux",
    description="Explicit local Coding workspace management and interactive attach.",
    default_application_id="coding.default",
)
def main(argv: Sequence[str] | None = None) -> int:
    return run_local_mux_entry(
        argv,
        build_parser=_parser,
        product_id="coding",
        run_service=mux_service.run_command,
        prepare_foreground=_prepare_foreground,
        load_presentation=_load_mux_presentation,
    )


if __name__ == "__main__":
    raise SystemExit(main())
