"""Host environment detection for platform-neutral backend routing.

Pure standard-library definitions shared below Product boundaries.  The probe
detects stable host facts (OS family, architecture, WSL status) that Harness
and Product composition use to select platform-specific runtime backends.
"""

from __future__ import annotations

import os
import platform
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, Protocol

OperatingSystemFamily = Literal["linux", "macos", "windows", "other"]

_OS_FAMILIES: frozenset[str] = frozenset({"linux", "macos", "windows", "other"})


@dataclass(frozen=True, slots=True)
class HostEnvironment:
    """Stable host facts used to select platform-specific runtime backends."""

    os_family: OperatingSystemFamily
    platform_name: str
    architecture: str
    is_wsl: bool = False

    def __post_init__(self) -> None:
        if self.os_family not in _OS_FAMILIES:
            raise ValueError(f"unsupported operating-system family: {self.os_family!r}")
        if not self.platform_name:
            raise ValueError("platform_name must be non-empty")
        if not self.architecture:
            raise ValueError("architecture must be non-empty")
        if self.is_wsl and self.os_family != "linux":
            raise ValueError("is_wsl requires the linux operating-system family")


def operating_system_family(platform_name: str) -> OperatingSystemFamily:
    """Normalize the existing ``sys.platform`` vocabulary for backend routing."""

    normalized = platform_name.strip().lower()
    if normalized.startswith("linux"):
        return "linux"
    if normalized == "darwin":
        return "macos"
    if normalized.startswith(("win32", "cygwin", "msys")):
        return "windows"
    return "other"


class HostEnvironmentProbe(Protocol):
    def detect(self) -> HostEnvironment: ...


@dataclass(frozen=True, slots=True)
class LocalHostEnvironmentProbe:
    """Detect host facts while allowing deterministic platform injection."""

    platform_name: str | None = None
    architecture: str | None = None
    environ: Mapping[str, str] | None = None

    def detect(self) -> HostEnvironment:
        platform_name = self.platform_name or sys.platform
        architecture = self.architecture or platform.machine() or "unknown"
        os_family = operating_system_family(platform_name)
        environ = os.environ if self.environ is None else self.environ
        is_wsl = os_family == "linux" and bool(
            environ.get("WSL_DISTRO_NAME") or environ.get("WSL_INTEROP")
        )
        return HostEnvironment(
            os_family=os_family,
            platform_name=platform_name.lower(),
            architecture=architecture.lower(),
            is_wsl=is_wsl,
        )


__all__ = [
    "HostEnvironment",
    "HostEnvironmentProbe",
    "LocalHostEnvironmentProbe",
    "OperatingSystemFamily",
    "operating_system_family",
]
