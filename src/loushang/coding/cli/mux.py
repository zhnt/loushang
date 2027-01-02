"""Explicit local Mux commands and Linux user service control."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.coding.hosted.local import CodingLocalCommandV1
    from loushang.harnesstui.mux.shell import HostedMuxShellV1

from loushang.apphost.integrations._foreground_client_control import (
    _LocalMuxPresentation,
    build_local_mux_parser,
    run_local_mux_entry,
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


def _load_mux_presentation() -> _LocalMuxPresentation[HostedMuxShellV1]:
    from loushang.harnesstui.mux.launch import bind_local_mux_presentation

    return bind_local_mux_presentation(product_id="coding")


def _load_local_command() -> type[CodingLocalCommandV1]:
    from ..hosted.local import CodingLocalCommandV1

    return CodingLocalCommandV1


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
        command_name="loushang-mux",
        load_service_control=_load_service_control, stream_service_logs=_stream_service_logs,
        load_local_command=_load_local_command,
        load_presentation=_load_mux_presentation,
    )


if __name__ == "__main__":
    raise SystemExit(main())
