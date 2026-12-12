"""Foreground workspace-capable AppHost for an external service manager.

The caller or external supervisor owns the process lifetime. The application
continuity lease owns its Mux history.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.apphost.local_application import run_foreground_named_mux_entry

if TYPE_CHECKING:
    from pathlib import Path


async def run_host(home: Path) -> None:
    from loushang.apphost.integrations._coding_launch import (
        run_coding_foreground_named_mux,
    )
    from loushang.coding.hosted.managed.local import CodingManagedLocalCommandV1

    await run_coding_foreground_named_mux(home, make_command=CodingManagedLocalCommandV1)


def main() -> None:
    run_foreground_named_mux_entry(description=__doc__, run_host=run_host)


if __name__ == "__main__":
    main()
