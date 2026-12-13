"""Coding profile for inert local data Wheel validation."""

from __future__ import annotations

from pathlib import Path

from loushang.harness.plugin_authoring.data_wheel_validation import (
    validate_author_data_wheel,
)
from loushang.harness.resources.packages._wheel_archive import (
    AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
    AUTHORED_DATA_WHEEL_FILENAME_PATTERN,
    AUTHORED_DATA_WHEEL_MAX_BYTES,
)
from loushang.harness.resources.packages.plugin_lifecycle.wheel import (
    PackageInspectionBudgetV1,
)

CODING_VALIDATED_DATA_WHEEL_KINDS = frozenset({"skill", "prompt"})

_BUDGET = PackageInspectionBudgetV1(
    max_entries=16,
    max_total_expanded_bytes=1024 * 1024,
    max_entry_expanded_bytes=1024 * 1024,
    max_path_length=512,
    max_path_components=32,
    max_metadata_bytes=128 * 1024,
    max_wall_time_ms=5000,
)

def coding_data_wheel_install_command(source: Path) -> list[str]:
    return ["loushang", "--install-package", str(source), "--package-scope", "project"]


def validate_coding_data_wheel(path: str | Path) -> dict[str, object]:
    """Check the authored Skill or Prompt against Coding's inert profile."""
    return validate_author_data_wheel(
        path,
        wheel_name=AUTHORED_DATA_WHEEL_FILENAME_PATTERN,
        filename_limit=AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
        maximum_bytes=AUTHORED_DATA_WHEEL_MAX_BYTES,
        supported_kinds=CODING_VALIDATED_DATA_WHEEL_KINDS,
        error_prefix="coding_data_wheel",
        profile_name=lambda kind: f"coding-data-{kind}-v1",
        install_command=coding_data_wheel_install_command,
        inspection_budget=_BUDGET,
    )


__all__ = ["validate_coding_data_wheel"]
