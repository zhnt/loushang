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
from loushang.apphost.integrations._foreground_launch import (
    run_installed_local_mux_service,
)
from loushang.apphost.integrations._foreground_launch import (
    run_installed_local_mux_service_process as run_installed_local_mux_service_process,
)
from loushang.apphost.integrations._foreground_process import (
    run_local_mux_process as _execute,  # noqa: F401 (installed evidence route)
)


def _load_service_control():
    from loushang.coding.hosted.managed.service import (
        ServiceControlError,
        control_managed_service,
    )

    return control_managed_service, ServiceControlError


def _stream_service_logs(**streams):
    from .lmux_command import ManagedMuxCommand

    return ManagedMuxCommand.run_local_service_logs(**streams)


_run_service = partial(
    run_installed_local_mux_service,
    command_name="loushang-mux",
    load_control=_load_service_control,
    stream_logs=_stream_service_logs,
)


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
        prepare_coding_foreground_local_mux,
    )

    from ..hosted.local import CodingLocalCommandV1

    return prepare_coding_foreground_local_mux(
        resolve_launch, root, endpoint, session_discovery, make_command=CodingLocalCommandV1,
    )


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
        run_service=_run_service,
        prepare_foreground=_prepare_foreground,
        load_presentation=_load_mux_presentation,
    )


if __name__ == "__main__":
    raise SystemExit(main())
