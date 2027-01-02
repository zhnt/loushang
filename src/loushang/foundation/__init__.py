"""Product-neutral, standard-library-only substrate for Loushang."""

from __future__ import annotations

from importlib import import_module
from typing import Any

_EXPORT_MODULES = {
    "HostEnvironment": "loushang.foundation.host_environment",
    "HostEnvironmentProbe": "loushang.foundation.host_environment",
    "LocalHostEnvironmentProbe": "loushang.foundation.host_environment",
    "OperatingSystemFamily": "loushang.foundation.host_environment",
    "PlatformPaths": "loushang.foundation.platform_paths",
    "operating_system_family": "loushang.foundation.host_environment",
    "resolve_platform_home": "loushang.foundation.platform_paths",
    "resolve_platform_paths": "loushang.foundation.platform_paths",
}

__all__ = sorted(_EXPORT_MODULES)


def __getattr__(name: str) -> Any:
    module_path = _EXPORT_MODULES.get(name)
    if module_path is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module_path), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(_EXPORT_MODULES))
