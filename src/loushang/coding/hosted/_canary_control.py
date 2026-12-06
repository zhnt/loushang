"""Coding state location and compatibility names for AppHost canary control."""

from __future__ import annotations

from pathlib import Path
from typing import Literal as Literal

from loushang.apphost.integrations._explicit_canary_state import (
    CODING_APPHOST_CANARY_CONTROL_CODEC,
    CODING_APPHOST_CANARY_CONTROL_VERSION,
    CodingAppHostCanaryControlError,
    CodingAppHostCanaryControlJournal,
    CodingAppHostCanaryControlRecordV1,
    CodingAppHostCanaryControlSnapshotV1,
)
from loushang.apphost.integrations._explicit_canary_state import (
    CanaryControlOperation as CanaryControlOperation,
)
from loushang.apphost.integrations._explicit_canary_state import (
    CanaryControlState as CanaryControlState,
)
from loushang.apphost.integrations._explicit_canary_state import (
    _encode_record as _encode_record,
)
from loushang.foundation.platform_paths import PlatformPaths, resolve_platform_paths


def default_coding_apphost_canary_control_path(
    *,
    platform_paths: PlatformPaths | None = None,
) -> Path:
    paths = platform_paths or resolve_platform_paths()
    return paths.state / "products" / "coding" / "apphost-explicit-canary-control.jsonl"


__all__ = [
    "CODING_APPHOST_CANARY_CONTROL_CODEC",
    "CODING_APPHOST_CANARY_CONTROL_VERSION",
    "CodingAppHostCanaryControlError",
    "CodingAppHostCanaryControlJournal",
    "CodingAppHostCanaryControlRecordV1",
    "CodingAppHostCanaryControlSnapshotV1",
    "default_coding_apphost_canary_control_path",
]
