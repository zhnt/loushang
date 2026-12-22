"""Product-neutral session observability binding.

The low-level sinks live in :mod:`loushang.foundation.observability`; this
module only binds CLI/session values to one runtime context and diagnostic
problem sink. Products may supply source classification and output directories.
"""

from __future__ import annotations

import shlex
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from loushang.foundation.observability import LogContext, ObservabilityLog, log_context
from loushang.foundation.observability.problem_text import (
    is_problem_log_line,
    recent_problem_store_lines,
)
from loushang.foundation.observability.records import ProblemRecord
from loushang.foundation.observability.runtime import (
    disable_debug_file,
    enable_debug_file,
    get_problem_store,
    observability_runtime_context,
    parse_scopes,
    path_from_args_or_env,
    session_log_label,
    value_from_args_or_env,
)
from loushang.foundation.platform_paths import (
    resolve_platform_paths,
)
from loushang.foundation.runtime_scope import RuntimeScope, RuntimeSweepReport
from loushang.harness.diagnostics.observability_bridge import (
    DiagnosticsProblemStore,
    diagnostic_source_for_problem,
)
from loushang.harness.diagnostics.runtime_provenance import (
    format_runtime_provenance_text,
)
from loushang.harness.diagnostics.types import DiagnosticSource

ProblemSourceResolver = Callable[[ProblemRecord], DiagnosticSource]


@contextmanager
def session_observability_context(
    *,
    args: Any,
    session: Any,
    cwd: str | Path,
    mode: str,
    source_resolver: ProblemSourceResolver | None = None,
    debug_dir: str | Path | None = None,
    trace_dir: str | Path | None = None,
    session_label: str | None = None,
) -> Iterator[None]:
    """Bind generic CLI/session observability values to the shared runtime."""

    cwd_path = Path(cwd).expanduser().resolve()
    session_id = _session_id(session)
    resolved_session_label = session_label or session_log_label(
        session_id, now=time.time()
    )
    debug_raw = value_from_args_or_env(args, "debug", "LOUSHANG_DEBUG_SCOPES")
    trace_raw = value_from_args_or_env(args, "trace", "LOUSHANG_TRACE_SCOPES")
    debug_scopes = parse_scopes(debug_raw, bare_default=("all",))
    trace_scopes = parse_scopes(trace_raw, bare_default=("all",))
    debug_path = _output_path(
        args,
        "debug_file",
        "LOUSHANG_DEBUG_FILE",
        debug_raw,
        debug_dir,
        resolved_session_label,
        ".log",
    )
    trace_path = _output_path(
        args,
        "trace_file",
        "LOUSHANG_TRACE_FILE",
        trace_raw,
        trace_dir,
        resolved_session_label,
        ".jsonl",
    )
    problem_sink = _problem_sink(session, source_resolver)
    with observability_runtime_context(
        session_id=session_id,
        cwd=cwd_path,
        mode=mode,
        debug_path=debug_path,
        debug_scopes=debug_scopes,
        trace_path=trace_path,
        trace_scopes=trace_scopes,
        problem_sink=problem_sink,
    ):
        yield


@contextmanager
def startup_observability_context(
    *,
    args: Any,
    services: Any,
    cwd: str | Path,
    source_resolver: ProblemSourceResolver | None = None,
    debug_dir: str | Path | None = None,
    trace_dir: str | Path | None = None,
    session_label: str | None = None,
) -> Iterator[None]:
    startup_session = SimpleNamespace(
        session_id=None,
        diagnostics_service=getattr(services, "diagnostics_service", None),
    )
    with session_observability_context(
        args=args,
        session=startup_session,
        cwd=cwd,
        mode="startup",
        source_resolver=source_resolver,
        debug_dir=debug_dir,
        trace_dir=trace_dir,
        session_label=session_label,
    ):
        yield


def enable_session_debug(
    *,
    session: Any,
    scopes: tuple[str, ...] = ("all",),
    debug_file: str | Path | None = None,
    debug_dir: str | Path | None = None,
) -> Path:
    session_id = _session_id(session)
    output_dir = (
        Path(debug_dir).expanduser()
        if debug_dir is not None
        else resolve_platform_paths().state / "debug"
    )
    debug_path = (
        Path(debug_file).expanduser().resolve()
        if debug_file is not None
        else output_dir / f"{session_log_label(session_id, now=time.time())}.log"
    )
    return enable_debug_file(debug_path, scopes=scopes)


def disable_session_debug() -> None:
    disable_debug_file()


def _output_path(
    args: Any,
    arg_name: str,
    env_name: str,
    raw_scope: str | None,
    output_dir: str | Path | None,
    session_label: str,
    suffix: str,
) -> Path | None:
    explicit = path_from_args_or_env(args, arg_name, env_name)
    if explicit:
        return Path(explicit).expanduser().resolve()
    if raw_scope is None:
        return None
    paths = resolve_platform_paths()
    base = (
        Path(output_dir).expanduser()
        if output_dir is not None
        else paths.state / "debug"
    )
    if suffix == ".jsonl" and output_dir is None:
        base = paths.state / "traces"
    return base / f"{session_label}{suffix}"


def _session_id(session: Any) -> str | None:
    try:
        value = getattr(session, "session_id", None)
    except Exception:
        return None
    return value if isinstance(value, str) and value else None


def _problem_sink(
    session: Any,
    source_resolver: ProblemSourceResolver | None,
) -> DiagnosticsProblemStore | None:
    diagnostics_service = getattr(session, "diagnostics_service", None)
    if diagnostics_service is None or not callable(
        getattr(diagnostics_service, "record", None)
    ):
        return None
    return DiagnosticsProblemStore(
        diagnostics_service,
        source_resolver=source_resolver or diagnostic_source_for_problem,
    )


def session_interaction_log_context(
    *, session_id: str | None, cwd: str, mode: str,
) -> AbstractContextManager[LogContext]:
    """Bind an interaction to its session while retaining the surrounding sinks."""
    return log_context(session_id=session_id, cwd=cwd, mode=mode)


def runtime_scope_log_context(scope: RuntimeScope) -> AbstractContextManager[LogContext]:
    return log_context(run_id=scope.run_id)


def log_runtime_sweep(logger: ObservabilityLog, report: RuntimeSweepReport) -> None:
    logger.debug_event(
        "runtime", "sweep",
        inspected=report.inspected, active=report.active, removed=report.removed,
        removed_bytes=report.removed_bytes, skipped=report.skipped, failed=report.failed,
    )


def format_session_debug_status(
    debug_path: Path,
    *,
    scopes: tuple[str, ...] = ("all",),
    cwd: str | None = None,
    read_runtime_identity: Callable[[], Mapping[str, object]],
    export_command: Callable[[str, Path], str],
) -> str:
    lines = [
        "Debug logging enabled:",
        str(debug_path),
        str(debug_path.parent / "latest"),
        f"Scopes: {','.join(scopes)}",
        "",
        format_runtime_provenance_text(read_runtime_identity()),
    ]
    if cwd:
        lines.extend(
            [
                "",
                "Diagnostics bundle:",
                export_command(cwd, debug_path),
            ]
        )
    recent = recent_debug_problem_lines(debug_path)
    if recent:
        lines.append("")
        lines.append("Recent debug problems:")
        lines.extend(recent)
    return "\n".join(lines)


def format_debug_export_command(
    *, cwd: str, debug_path: Path, program: str, relative_output: Path,
) -> str:
    root = Path(cwd).expanduser().resolve(strict=False)
    output_path = root / relative_output
    parts = [
        program,
        "diag",
        "export",
        "--cwd",
        str(root),
        "--output",
        str(output_path),
        "--debug-file",
        str(debug_path),
    ]
    return " ".join(shlex.quote(part) for part in parts)



def bind_session_debug_reporting(
    *,
    program: str,
    relative_output: Path,
    read_identity: Callable[[str | None], Mapping[str, object]],
):
    """Use one export profile for the status report and standalone command text."""
    def debug_export_command(*, cwd: str, debug_path: Path) -> str:
        return format_debug_export_command(
            cwd=cwd, debug_path=debug_path, program=program, relative_output=relative_output,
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
            read_runtime_identity=lambda: read_identity(cwd) if runtime_identity is None else runtime_identity,
            export_command=lambda root, path: debug_export_command(cwd=root, debug_path=path),
        )

    return debug_status_text, debug_export_command

def recent_debug_problem_lines(debug_path: Path, *, limit: int = 8) -> list[str]:
    problem_lines = recent_problem_store_lines(get_problem_store(), limit=limit)
    if problem_lines:
        return problem_lines
    try:
        lines = debug_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    summaries = [line for line in lines if is_problem_log_line(line)]
    return summaries[-limit:]


__all__ = [
    "ProblemSourceResolver",
    "disable_session_debug",
    "enable_session_debug",
    "format_debug_export_command",
    "format_session_debug_status",
    "log_runtime_sweep",
    "recent_debug_problem_lines",
    "runtime_scope_log_context",
    "session_interaction_log_context",
    "session_observability_context",
    "startup_observability_context",
]
