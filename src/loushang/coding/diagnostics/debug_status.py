"""Coding diagnostics paths and report entry points."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from loushang.coding.diagnostics.profile import coding_runtime_identity
from loushang.harness.diagnostics.observability_runtime import (
    format_debug_export_command,
    format_session_debug_status,
)
from loushang.harness.diagnostics.observability_runtime import (
    recent_debug_problem_lines as recent_debug_problem_lines,
)


def debug_status_text(
    debug_path: Path,
    *,
    scopes: tuple[str, ...] = ("all",),
    cwd: str | None = None,
    runtime_identity: Mapping[str, object] | None = None,
) -> str:
    return format_session_debug_status(
        debug_path, scopes=scopes, cwd=cwd,
        read_runtime_identity=lambda: (
            coding_runtime_identity(cwd=cwd) if runtime_identity is None else runtime_identity
        ),
        export_command=lambda root, path: debug_export_command(cwd=root, debug_path=path),
    )


def debug_export_command(*, cwd: str, debug_path: Path) -> str:
    return format_debug_export_command(
        cwd=cwd, debug_path=debug_path, program="loushang",
        relative_output=Path(".loushang", "diagnostics", "loushang-diag.zip"),
    )


__all__ = ["debug_export_command", "debug_status_text", "recent_debug_problem_lines"]
