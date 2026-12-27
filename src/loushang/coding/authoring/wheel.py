"""Project a single validated data Wheel for local distribution."""

from __future__ import annotations

from pathlib import Path

from loushang.harness.cli._plugin_diagnostics import WheelCandidate


def inspect_wheel(source: Path) -> WheelCandidate | None:
    from loushang.plugin.artifacts.wheels.validation import DataWheelRefusal
    from loushang.plugin.authoring.coding.validation import inspect_coding_data_wheel

    result = inspect_coding_data_wheel(source)
    if isinstance(result, DataWheelRefusal):
        return None
    identity = result.identity
    return WheelCandidate(
        identity.plugin_id, identity.version, identity.digest,
        result.kind, result.contribution_id, result.resource_name,
        tuple((item.kind, item.contribution_id, item.name) for item in result.resources),
    )
