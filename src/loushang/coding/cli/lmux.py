"""Coding entrypoint for the Linux managed mux."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.apphost.managed.command_line import run_managed_mux_entry


def _load_command():
    from .lmux_command import ManagedMuxCommand

    return ManagedMuxCommand.run_command


def main(argv: Sequence[str] | None = None) -> int:
    return run_managed_mux_entry(
        argv, program="lmux", description="Linux named workspace muxes (managed preview).",
        load_command=_load_command,
        product_id="coding", application_id="coding.default",
    )


if __name__ == "__main__":
    raise SystemExit(main())
