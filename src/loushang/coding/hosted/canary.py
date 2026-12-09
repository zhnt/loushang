"""Installed Coding CLI seam for the native process host."""

from __future__ import annotations

from pathlib import Path as Path

from loushang.apphost.integrations._coding_explicit_canary import (
    CODING_APPHOST_CANARY_MAX_PROTOCOL_BYTES,
    CODING_APPHOST_CANARY_MAX_TRANSITIONS,
    CODING_APPHOST_CANARY_REPORT_VERSION,
    CODING_APPHOST_CANARY_TIMEOUT_SECONDS,
    CodingAppHostCanaryError,
    CodingAppHostCanaryReportV1,
    CodingAppHostCanaryRequestV1,
    run_coding_apphost_canary,
)
from loushang.apphost.integrations._coding_explicit_canary import (
    CodingAppHostCanaryOperation as CodingAppHostCanaryOperation,
)
from loushang.apphost.integrations._coding_explicit_canary import (
    CodingAppHostCanaryState as CodingAppHostCanaryState,
)
from loushang.apphost.integrations._explicit_canary_state import (
    CodingAppHostCanaryControlError as CodingAppHostCanaryControlError,
)

__all__ = [
    "CODING_APPHOST_CANARY_MAX_PROTOCOL_BYTES",
    "CODING_APPHOST_CANARY_MAX_TRANSITIONS",
    "CODING_APPHOST_CANARY_REPORT_VERSION",
    "CODING_APPHOST_CANARY_TIMEOUT_SECONDS",
    "CodingAppHostCanaryError",
    "CodingAppHostCanaryReportV1",
    "CodingAppHostCanaryRequestV1",
    "run_coding_apphost_canary",
]
