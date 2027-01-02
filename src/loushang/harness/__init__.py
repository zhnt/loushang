"""Public Harness entrypoints without eager optional runtime imports."""

from __future__ import annotations

from typing import Any

_EXPORT_MODULES = {
    "AgentEventSink": "loushang.harness.types",
    "AgentRunMode": "loushang.harness.types",
    "AgentRunResult": "loushang.harness.types",
    "AgentRunSpec": "loushang.harness.types",
    "AgentRunStatus": "loushang.harness.types",
    "run_agent": "loushang.harness.runner",
    "ResourceBootstrapPorts": "loushang.harness.bootstrap",
    "ResourceBootstrapResult": "loushang.harness.bootstrap",
    "ResourceBootstrapRuntime": "loushang.harness.bootstrap",
    "BootstrapActivationPlan": "loushang.harness.bootstrap",
    "BootstrapActivationResult": "loushang.harness.bootstrap",
    "BootstrapActivationRuntime": "loushang.harness.bootstrap",
}


def __getattr__(name: str) -> Any:
    from loushang.harness.sdk_surface import resolve_sdk_export

    return resolve_sdk_export(name, _EXPORT_MODULES, globals())


def __dir__() -> list[str]:
    return sorted({*globals(), *_EXPORT_MODULES})


__all__ = list(_EXPORT_MODULES)
