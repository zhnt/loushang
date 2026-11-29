"""Foreground workspace-capable AppHost for an external service manager.

launchd owns the process lifetime. The application continuity lease owns its
Mux history; no second native-process registry or watchdog is introduced.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from loushang.apphost.local_application import (
    ForegroundNamedMuxProvisioner,
    run_foreground_named_mux_application,
)
from loushang.coding.hosted.managed.bootstrap import CodingManagedApplicationLaunchV1
from loushang.coding.hosted.managed.local import (
    CodingManagedLocalCommandV1,
    CodingManagedLocalLaunchV1,
)
from loushang.foundation.platform_paths import resolve_platform_home


class NamedMuxProvisioner(ForegroundNamedMuxProvisioner):
    """Bind the original foreground Mux authority to the Coding application."""

    def __init__(self, application_root: Path) -> None:
        super().__init__(application_root, application_id="coding.default")


async def run_host(home: Path) -> None:
    def build(
        application: Path, connections: Path, provisioner: ForegroundNamedMuxProvisioner,
    ) -> CodingManagedLocalCommandV1:
        return CodingManagedLocalCommandV1(CodingManagedLocalLaunchV1(
            CodingManagedApplicationLaunchV1(
                home, application, "coding.default", home / "data/sessions",
            ), connections, "workspace", session_discovery=True,
            instance_id=provisioner.instance, managed_mux=provisioner.binding,
        ))

    await run_foreground_named_mux_application(
        home, home / "state/macos-host", provision=NamedMuxProvisioner, build=build,
    )


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    asyncio.run(run_host(resolve_platform_home()))


if __name__ == "__main__":
    main()
