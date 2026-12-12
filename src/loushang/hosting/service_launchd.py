"""Read-only detection of the previous per-user launchd installation."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path


class LaunchdJobError(RuntimeError):
    """A stable failure without native output or local paths."""


def _launchctl(*arguments: str) -> int:
    try:
        return subprocess.run(
            ["/bin/launchctl", *arguments], capture_output=True, check=False, timeout=5,
        ).returncode
    except (OSError, subprocess.SubprocessError):
        raise LaunchdJobError("management_unavailable") from None


class LaunchdUserJob:
    """Check whether an old job is still registered in the user's domain."""

    _domain: str
    _target: str

    def __init__(self, label: str) -> None:
        if sys.platform != "darwin":
            raise LaunchdJobError("platform_unsupported")
        getuid = getattr(os, "getuid", None)
        if not callable(getuid):
            raise LaunchdJobError("platform_unsupported")
        self._domain = f"user/{getuid()}"
        self._target = f"{self._domain}/{label}"

    def observe(self) -> str:
        if _launchctl("print", self._target) == 0:
            return "registered"
        if _launchctl("print", self._domain) != 0:
            raise LaunchdJobError("management_unavailable")
        return "not_running"


def require_stopped_legacy_user_job(
    marker: Path,
    *,
    make_label: Callable[[], str],
    job_factory: Callable[[str], LaunchdUserJob],
    failure: Callable[[str], Exception],
) -> None:
    """Fence a replacement while the marker's prior user job is registered."""
    if not marker.exists():
        return
    label = make_label()
    try:
        job_state = job_factory(label).observe()
    except LaunchdJobError as error:
        raise failure(str(error)) from error
    if job_state != "not_running":
        raise failure("legacy_service_active")
