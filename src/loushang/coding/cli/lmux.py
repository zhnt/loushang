"""Coding entrypoint for the Linux managed mux."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from loushang.apphost.managed.command_line import (
    build_managed_mux_parser,
    parse_managed_mux_arguments,
)


def _parser() -> argparse.ArgumentParser:
    return build_managed_mux_parser(
        program="lmux",
        description="Linux named workspace muxes (managed preview).",
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parse_managed_mux_arguments(parser, argv, stdin=sys.stdin, stdout=sys.stdout)
    if getattr(args, "server_action", None) == "provision-tunnel":
        from loushang.apphost.managed.defaults import resolve_managed_defaults
        from loushang.coding.hosted.tunnel import provision_app_tunnel

        try:
            defaults = resolve_managed_defaults()
            path = provision_app_tunnel(defaults.platform.home, args.port)
        except FileExistsError:
            parser.error("app tunnel directory already exists")
        except FileNotFoundError:
            parser.error("initialize Loushang home before provisioning a tunnel")
        print(path)
        return 0

    from .lmux_command import execute

    return execute(args, stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
