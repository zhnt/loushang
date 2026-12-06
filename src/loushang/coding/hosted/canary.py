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
    run_explicit_coding_canary,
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
from loushang.hosting import create_process_host
from loushang.hosting.process_probe import ProcessHostFactory


async def run_coding_apphost_canary(
    request: CodingAppHostCanaryRequestV1,
    *,
    process_host_factory: ProcessHostFactory = create_process_host,
) -> CodingAppHostCanaryReportV1:
    """Execute one explicit control operation or settled native canary run."""
    return await run_explicit_coding_canary(request, process_host_factory=process_host_factory)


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
