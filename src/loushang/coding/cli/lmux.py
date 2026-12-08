"""Coding entrypoint for the Linux managed mux."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from loushang.apphost.managed.command_line import run_managed_mux_entry


def _execute(args: argparse.Namespace) -> int:
    from .lmux_command import execute

    return execute(args, stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)


def _load_tunnel_provisioner():
    from loushang.coding.hosted.tunnel import provision_app_tunnel

    return provision_app_tunnel


def main(argv: Sequence[str] | None = None) -> int:
    return run_managed_mux_entry(
        argv, program="lmux", description="Linux named workspace muxes (managed preview).",
        stdin=sys.stdin, stdout=sys.stdout, execute=_execute,
        load_tunnel_provisioner=_load_tunnel_provisioner,
    )


if __name__ == "__main__":
    raise SystemExit(main())
