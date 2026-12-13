"""Installed Coding entry for an AppHost managed child."""

from __future__ import annotations

import sys
from pathlib import Path

from loushang.apphost.managed.bootstrap import (
    ManagedChildBootstrapV1 as ManagedChildBootstrapV1,
)
from loushang.apphost.managed.bootstrap import (
    bind_coding_managed_child_process,
)
from loushang.apphost.managed.invocation import (
    InstalledManagedLaunchProfile,
    bind_managed_child_launch_request,
)

APPLICATION_ID = "coding.default"
ENDPOINT = "workspace"


def check_coding_managed_start(host_root: str) -> None:
    """Require the previous Coding launchd job to be gone before a new launch."""
    if sys.platform == "darwin":
        _load_legacy_cutover().require_legacy_job_stopped(Path(host_root))


coding_managed_process_request = bind_managed_child_launch_request(
    product_id="coding",
    module="loushang.coding.hosted.managed.process",
    default_session_directory="data/sessions",
)

_MANAGED_LAUNCH = InstalledManagedLaunchProfile(
    product_id="coding", application_id=APPLICATION_ID, endpoint=ENDPOINT,
    read_request=lambda: coding_managed_process_request, check_start=check_coding_managed_start,
)


def _load_command():
    from loushang.coding.hosted.managed.local import CodingManagedLocalCommandV1

    return CodingManagedLocalCommandV1


def _load_legacy_cutover():
    from loushang.coding.hosted import macos_service

    return macos_service


main = bind_coding_managed_child_process(
    profile=_MANAGED_LAUNCH, load_command=_load_command,
    load_legacy_root=lambda: _load_legacy_cutover().legacy_application_root,
)


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["check_coding_managed_start", "coding_managed_process_request"]
