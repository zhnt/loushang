"""Coding diagnostics paths and report entry points."""

from __future__ import annotations

from pathlib import Path

from loushang.coding.diagnostics.profile import coding_runtime_identity
from loushang.harness.diagnostics.observability_runtime import (
    bind_session_debug_reporting,
)
from loushang.harness.diagnostics.observability_runtime import (
    recent_debug_problem_lines as recent_debug_problem_lines,
)

debug_status_text, debug_export_command = bind_session_debug_reporting(
    program="loushang",
    relative_output=Path(".loushang", "diagnostics", "loushang-diag.zip"),
    read_identity=lambda cwd: coding_runtime_identity(cwd=cwd),
)


__all__ = ["debug_export_command", "debug_status_text", "recent_debug_problem_lines"]
