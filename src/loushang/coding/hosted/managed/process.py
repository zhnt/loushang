"""Installed Coding entry for an AppHost managed child."""

from __future__ import annotations

import sys
from pathlib import Path

from loushang.apphost.managed.bootstrap import (
    ManagedChildApplicationPreparation,
    bind_managed_child_process,
)
from loushang.apphost.managed.bootstrap import (
    ManagedChildBootstrapV1 as ManagedChildBootstrapV1,
)
from loushang.apphost.managed.bootstrap import (
    run_managed_child_entry as run_managed_child_entry,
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
        from loushang.coding.hosted.macos_service import require_legacy_job_stopped

        require_legacy_job_stopped(Path(host_root))


coding_managed_process_request = bind_managed_child_launch_request(
    product_id="coding",
    module="loushang.coding.hosted.managed.process",
    default_session_directory="data/sessions",
)

_MANAGED_LAUNCH = InstalledManagedLaunchProfile(
    product_id="coding", application_id=APPLICATION_ID, endpoint=ENDPOINT,
    read_request=lambda: coding_managed_process_request, check_start=check_coding_managed_start,
)


def _load_application() -> ManagedChildApplicationPreparation:
    from loushang.apphost.integrations._coding_launch import (
        create_coding_managed_local_launch,
    )
    from loushang.apphost.local_application import _prepare_managed_local_child
    from loushang.coding.hosted.managed.local import CodingManagedLocalCommandV1

    return _prepare_managed_local_child(
        profile=_MANAGED_LAUNCH, make_launch=create_coding_managed_local_launch,
        make_command=CodingManagedLocalCommandV1, load_legacy_root=_load_legacy_root,
    )



def _load_legacy_root():
    from loushang.coding.hosted.macos_service import legacy_application_root

    return legacy_application_root


main = bind_managed_child_process(product_id=_MANAGED_LAUNCH.product_id, load_application=_load_application)


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["check_coding_managed_start", "coding_managed_process_request"]
