"""Coding profile for inert local data Wheel validation."""

from __future__ import annotations

from pathlib import Path
from re import Pattern
from typing import TypedDict

from loushang.plugin.artifacts.wheels.archive import (
    AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
    AUTHORED_DATA_WHEEL_FILENAME_PATTERN,
    AUTHORED_DATA_WHEEL_MAX_BYTES,
)
from loushang.plugin.artifacts.wheels.inspection import (
    InspectionLimits,
)
from loushang.plugin.artifacts.wheels.validation import (
    DataWheelFacts,
    DataWheelRefusal,
    check_data_wheel,
)
from loushang.plugin.authoring.wheel_report import (
    validate_author_data_wheel,
)

CODING_VALIDATED_DATA_WHEEL_KINDS = frozenset({"skill", "prompt"})

_BUDGET = InspectionLimits(
    max_entries=16,
    max_total_expanded_bytes=1024 * 1024,
    max_entry_expanded_bytes=1024 * 1024,
    max_path_length=512,
    max_path_components=32,
    max_metadata_bytes=128 * 1024,
    max_wall_time_ms=5000,
)


class _ValidationOptions(TypedDict):
    wheel_name: Pattern[str]
    filename_limit: int
    maximum_bytes: int
    supported_kinds: frozenset[str]
    error_prefix: str
    inspection_budget: InspectionLimits


def _options() -> _ValidationOptions:
    return _ValidationOptions(
        wheel_name=AUTHORED_DATA_WHEEL_FILENAME_PATTERN,
        filename_limit=AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
        maximum_bytes=AUTHORED_DATA_WHEEL_MAX_BYTES,
        supported_kinds=CODING_VALIDATED_DATA_WHEEL_KINDS,
        error_prefix="coding_data_wheel",
        inspection_budget=_BUDGET,
    )


def inspect_coding_data_wheel(source: Path) -> DataWheelFacts | DataWheelRefusal:
    return check_data_wheel(source, **_options())


def coding_data_wheel_install_command(source: Path) -> list[str]:
    return ["loushang", "--install-package", str(source), "--package-scope", "project"]


def validate_coding_data_wheel(path: str | Path) -> dict[str, object]:
    """Check the authored Skill or Prompt against Coding's inert profile."""
    return validate_author_data_wheel(
        path,
        profile_name=lambda kind: f"coding-data-{kind}-v1",
        install_command=coding_data_wheel_install_command,
        **_options(),
    )


__all__ = ["validate_coding_data_wheel"]
