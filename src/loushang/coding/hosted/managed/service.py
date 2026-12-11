"""Coding policy and safe errors for the AppHost managed service control."""

from __future__ import annotations

from loushang.apphost.managed.coordinator import control_installed_managed_service
from loushang.apphost.managed.invocation import bind_installed_managed_launch_context
from loushang.apphost.managed.starter import ManagedLaunchRequestFactoryV1
from loushang.coding.hosted.managed.process import (
    APPLICATION_ID,
    ENDPOINT,
    check_coding_managed_start,
    coding_managed_process_request,
)


class ServiceControlError(RuntimeError):
    """A safe lifecycle error for command clients."""


async def control_managed_service(
    operation: str,
    expected: str | None,
    *,
    request_factory: ManagedLaunchRequestFactoryV1 | None = None,
) -> dict[str, object]:
    return await control_installed_managed_service(
        operation, expected, service_alias="coding", application_id=APPLICATION_ID, endpoint=ENDPOINT,
        select_request_factory=lambda: request_factory or bind_installed_managed_launch_context(
            lambda: coding_managed_process_request,
        ),
        check_host_start=check_coding_managed_start,
        error_factory=ServiceControlError,
    )
