"""Foreground workspace-capable AppHost for an external service manager.

The caller or external supervisor owns the process lifetime. The application
continuity lease owns its Mux history.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from loushang.apphost.integrations._coding_launch import (
    CodingManagedApplicationLaunchV1,
    CodingManagedLocalLaunchV1,
)
from loushang.apphost.local_application import (
    ForegroundNamedMuxProvisioner,
    run_foreground_named_mux_application,
)
from loushang.coding.hosted.managed.local import CodingManagedLocalCommandV1
from loushang.foundation.platform_paths import resolve_platform_home


class NamedMuxProvisioner(ForegroundNamedMuxProvisioner):
    """Bind the original foreground Mux authority to the Coding application."""

    def __init__(self, application_root: Path) -> None:
        super().__init__(application_root, application_id="coding.default")


async def run_host(home: Path) -> None:
    await run_foreground_named_mux_application(
        home, home / "state/macos-host",
        application_id="coding.default", endpoint="workspace", session_root=home / "data/sessions",
        make_application=CodingManagedApplicationLaunchV1,
        make_launch=CodingManagedLocalLaunchV1, make_command=CodingManagedLocalCommandV1,
    )


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    asyncio.run(run_host(resolve_platform_home()))


if __name__ == "__main__":
    main()
