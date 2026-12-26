"""Present an inert Wheel check as the existing author-facing report."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from re import Pattern

from loushang.plugin.artifacts.wheels.inspection import InspectionLimits
from loushang.plugin.artifacts.wheels.validation import (
    DataWheelRefusal,
    check_data_wheel,
)


def validate_author_data_wheel(
    path: str | Path,
    *,
    wheel_name: Pattern[str],
    filename_limit: int,
    maximum_bytes: int,
    supported_kinds: frozenset[str],
    error_prefix: str,
    profile_name: Callable[[str], str],
    install_command: Callable[[Path], list[str]],
    inspection_budget: InspectionLimits,
) -> dict[str, object]:
    """Check captured Wheel bytes against an authoring profile for Markdown Resources."""

    source = Path(path).expanduser().absolute()
    base: dict[str, object] = {
        "artifactPath": str(source),
        "productAdmission": "not_checked",
        "productSelection": "not_checked",
        "productUse": "not_checked",
    }
    result = check_data_wheel(
        source,
        wheel_name=wheel_name,
        filename_limit=filename_limit,
        maximum_bytes=maximum_bytes,
        supported_kinds=supported_kinds,
        error_prefix=error_prefix,
        inspection_budget=inspection_budget,
    )
    identity = result.identity
    if identity is not None:
        base.update(
            pluginId=identity.plugin_id,
            version=identity.version,
            sha256=identity.digest,
        )
    if isinstance(result, DataWheelRefusal):
        return _failure(base, result.code)
    if result.resources:
        return {**base, "profile": profile_name("bundle"), "resources": [item.report() for item in result.resources],
                "diagnostics": [], "valid": True, "validationResult": "passed",
                "targetInstallCommand": install_command(source)}
    kind = result.kind
    contribution_id = result.contribution_id
    return {
        **base,
        "contributionId": contribution_id,
        "diagnostics": [],
        "profile": profile_name(kind),
        "resourceKind": kind,
        "targetInstallCommand": install_command(source),
        "valid": True,
        "validationResult": "passed",
    }


def _failure(base: dict[str, object], code: str) -> dict[str, object]:
    return {
        **base,
        "diagnostics": [{"code": code}],
        "valid": False,
        "validationResult": "failed",
    }
