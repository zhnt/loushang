"""Cut over existing macOS installations to the managed local AppHost."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from loushang.apphost.local_application import _legacy_foreground_application_root
from loushang.coding.hosted.managed.service import ServiceControlError
from loushang.hosting.service_launchd import (
    LaunchdJobError as LaunchdJobError,
)
from loushang.hosting.service_launchd import (
    LaunchdUserJob,
    require_stopped_legacy_user_job,
)


def require_legacy_job_stopped(home: Path) -> None:
    require_stopped_legacy_user_job(
        home / "state/macos-host/host.plist",
        make_label=lambda: "ai.loushang.host." + sha256(str(home).encode()).hexdigest()[:20],
        job_factory=LaunchdUserJob,
        failure=ServiceControlError,
    )


def legacy_application_root(home: Path, managed_root: Path) -> Path | None:
    # Workspace scope and Session store IDs depend on these absolute paths.
    return _legacy_foreground_application_root(
        home / "state/macos-host", managed_root,
        application_id="coding.default", marker_name="host.plist",
    )
