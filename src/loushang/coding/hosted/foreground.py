"""Foreground workspace-capable AppHost for an external service manager.

The caller or external supervisor owns the process lifetime. The application
continuity lease owns its Mux history.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path

from loushang.apphost.local_application import run_foreground_named_mux_entry

from .managed import _load_command


async def run_host(home: Path) -> None:
    from loushang.apphost.integrations._coding_launch import (
        run_coding_foreground_named_mux,
    )

    await run_coding_foreground_named_mux(home, load_command=_load_command)


main = partial(run_foreground_named_mux_entry, description=__doc__, run_host=run_host)


if __name__ == "__main__":
    main()
