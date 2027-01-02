"""Coding entrypoint for the Linux managed mux."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from typing import TextIO

from loushang.apphost.managed.command_line import run_managed_mux_entry


def _load_command():
    from .lmux_command import ManagedMuxCommand

    return ManagedMuxCommand.run_command


def _observe(stdout: TextIO) -> int:
    from .lmux_command import observe

    return observe(stdout)


def _observe_service(stdin: TextIO, stdout: TextIO) -> int:
    from .lmux_command import observe_service

    return observe_service(stdin, stdout)


def main(argv: Sequence[str] | None = None) -> int:
    return run_managed_mux_entry(
        argv, program="lmux", description="Linux named workspace muxes (managed preview).",
        load_command=_load_command, observe_service=_observe_service, observe=_observe if sys.platform == "linux" else None,
        product_id="coding", application_id="coding.default",
    )


if __name__ == "__main__":
    raise SystemExit(main())
