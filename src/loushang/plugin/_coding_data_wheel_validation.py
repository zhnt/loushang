"""Coding profile for inert local data Wheel validation."""

from __future__ import annotations

import re
from pathlib import Path

from loushang.harness.plugin_authoring.data_wheel_validation import (
    validate_author_data_wheel,
)
from loushang.harness.resources.packages.plugin_lifecycle.wheel import (
    PackageInspectionBudgetV1,
)

_WHEEL_NAME = re.compile(
    r"(?P<plugin>[a-z][a-z0-9]*)-(?P<version>[0-9]+(?:\.[0-9]+){0,2})-py3-none-any\.whl\Z"
)
_MAX_WHEEL_BYTES = 2 * 1024 * 1024
_BUDGET = PackageInspectionBudgetV1(
    max_entries=16,
    max_total_expanded_bytes=1024 * 1024,
    max_entry_expanded_bytes=1024 * 1024,
    max_path_length=512,
    max_path_components=32,
    max_metadata_bytes=128 * 1024,
    max_wall_time_ms=5000,
)

def validate_coding_data_wheel(path: str | Path) -> dict[str, object]:
    """Check the authored Skill or Prompt against Coding's inert profile."""
    return validate_author_data_wheel(
        path,
        wheel_name=_WHEEL_NAME,
        filename_limit=180,
        maximum_bytes=_MAX_WHEEL_BYTES,
        supported_kinds=frozenset({"skill", "prompt"}),
        error_prefix="coding_data_wheel",
        profile_name=lambda kind: f"coding-data-{kind}-v1",
        install_command=lambda source: [
            "loushang", "--install-package", str(source), "--package-scope", "project",
        ],
        inspection_budget=_BUDGET,
    )


__all__ = ["validate_coding_data_wheel"]
