"""Coding policy and safe errors for the AppHost managed service control."""

from __future__ import annotations

from loushang.apphost.managed.coordinator import bind_installed_managed_service
from loushang.apphost.managed.starter import ManagedLaunchRequestFactoryV1
from loushang.coding.hosted.managed.process import _MANAGED_LAUNCH


class ServiceControlError(RuntimeError):
    """A safe lifecycle error for command clients."""


_control_service = bind_installed_managed_service(_MANAGED_LAUNCH, error_factory=ServiceControlError)


async def control_managed_service(
    operation: str,
    expected: str | None,
    *,
    request_factory: ManagedLaunchRequestFactoryV1 | None = None,
) -> dict[str, object]:
    return await _control_service(operation, expected, request_factory=request_factory)
