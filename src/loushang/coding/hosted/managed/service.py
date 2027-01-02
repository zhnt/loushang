"""Coding policy and safe errors for the AppHost managed service control."""

from __future__ import annotations

from loushang.apphost.managed.coordinator import bind_installed_managed_service
from loushang.coding.hosted.managed.process import _MANAGED_LAUNCH


class ServiceControlError(RuntimeError):
    """A safe lifecycle error for command clients."""


control_managed_service = bind_installed_managed_service(
    _MANAGED_LAUNCH, error_factory=ServiceControlError,
)
