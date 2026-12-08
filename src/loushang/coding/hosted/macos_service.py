"""Cut over existing macOS installations to the managed local AppHost."""

from __future__ import annotations

from pathlib import Path

from loushang.apphost.local_application import LegacyForegroundApplicationCutover
from loushang.coding.hosted.managed.service import ServiceControlError
from loushang.hosting.service_launchd import (
    LaunchdJobError as LaunchdJobError,
)
from loushang.hosting.service_launchd import LaunchdUserJob

_CUTOVER = LegacyForegroundApplicationCutover(
    state_directory="state/macos-host", marker_name="host.plist",
    job_label_prefix="ai.loushang.host.", application_id="coding.default",
)


def require_legacy_job_stopped(home: Path) -> None:
    _CUTOVER.require_stopped(home, job_factory=LaunchdUserJob, failure=ServiceControlError)


def legacy_application_root(home: Path, managed_root: Path) -> Path | None:
    return _CUTOVER.application_root(home, managed_root)
