from __future__ import annotations

import asyncio
import sys

from loushang.coding.cli.__main__ import run_cli


def main() -> None:
    if sys.argv[1:2] == ["service"]:
        from loushang.apphost.integrations._foreground_launch import (
            run_installed_local_mux_service_process,
        )

        raise SystemExit(run_installed_local_mux_service_process(sys.argv[1:]))
    raise SystemExit(asyncio.run(run_cli(("--tui", *sys.argv[1:]))))


__all__ = ["main"]
