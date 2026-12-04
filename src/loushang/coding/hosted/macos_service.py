"""Cut over existing macOS installations to the managed local AppHost."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from loushang.apphost.local_application import _legacy_foreground_application_root
from loushang.coding.hosted.managed.service import ServiceControlError
from loushang.hosting.service_launchd import LaunchdJobError, LaunchdUserJob


def require_legacy_job_stopped(home: Path) -> None:
    if not (home / "state/macos-host/host.plist").exists():
        return
    label = "ai.loushang.host." + sha256(str(home).encode()).hexdigest()[:20]
    try:
        job_state = LaunchdUserJob(label).observe()
    except LaunchdJobError as error:
        raise ServiceControlError(str(error)) from error
    if job_state != "not_running":
        raise ServiceControlError("legacy_service_active")


def legacy_application_root(home: Path, managed_root: Path) -> Path | None:
    # Workspace scope and Session store IDs depend on these absolute paths.
    return _legacy_foreground_application_root(
        home / "state/macos-host", managed_root,
        application_id="coding.default", marker_name="host.plist",
    )
