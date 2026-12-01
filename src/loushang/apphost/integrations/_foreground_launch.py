"""Path admission and command-line inputs for explicit foreground launches."""

from __future__ import annotations

from argparse import ArgumentParser, Namespace, _SubParsersAction
from collections.abc import Mapping
from itertools import combinations
from pathlib import Path
from typing import TextIO

from ..managed.paths import _overlaps, _overlaps_session_storage

_PATH_OPTIONS = ("workspace", "application-root", "cwd-sessions", "home-sessions")


def add_foreground_launch_arguments(
    parser: ArgumentParser,
    *,
    default_application_id: str,
    help_text: Mapping[str, str] | None = None,
    application_id_last: bool = False,
) -> None:
    help_text = help_text or {}
    options = list(_PATH_OPTIONS)
    options.insert(len(options) if application_id_last else 2, "application-id")
    for option in options:
        if option == "application-id":
            parser.add_argument(
                "--application-id", default=default_application_id, help=help_text.get(option)
            )
        else:
            parser.add_argument(f"--{option}", type=Path, required=True, help=help_text.get(option))


def resolve_foreground_launch_arguments(
    args: Namespace,
) -> tuple[Path, Path, str, Path, Path]:
    """Canonicalize the same four paths in every foreground entry point."""
    return (
        args.workspace.expanduser().resolve(),
        args.application_root.expanduser().resolve(),
        args.application_id,
        args.cwd_sessions.expanduser().resolve(),
        args.home_sessions.expanduser().resolve(),
    )


def add_local_mux_arguments(
    parser: ArgumentParser,
    *,
    default_application_id: str,
) -> tuple[_SubParsersAction[ArgumentParser], ArgumentParser]:
    """Register explicit local connection and Mux operations."""
    parser.add_argument(
        "--connection-root",
        type=Path,
        help="exact private connection-record directory; parent must exist",
    )
    parser.add_argument(
        "--endpoint", help="explicit application endpoint name"
    )
    commands = parser.add_subparsers(dest="action", required=True)
    serve = commands.add_parser(
        "serve", help="run the application in this foreground process"
    )
    add_foreground_launch_arguments(serve, default_application_id=default_application_id)
    serve.add_argument(
        "--session-discovery", action="store_true",
        help="explicitly advertise bounded discovery in the authenticated record",
    )
    serve.add_argument(
        "--describe", action="store_true", help="print path-free selectors without IO"
    )
    commands.add_parser("list", help="list named muxes without attaching")
    create = commands.add_parser("create", help="create an empty named mux")
    create.add_argument("name")
    attach = commands.add_parser(
        "attach", help="control one mux in this terminal; exit only detaches"
    )
    attach.add_argument("name")
    close = commands.add_parser(
        "close", help="close a mux and its execution; not detach"
    )
    close.add_argument("name")
    close.add_argument(
        "--yes",
        action="store_true",
        required=True,
        help="confirm the destructive intent",
    )
    commands.add_parser(
        "stop",
        help="request application stop; acknowledgement is not completed cleanup",
    )
    return commands, serve


def require_local_mux_arguments(
    parser: ArgumentParser,
    args: Namespace,
    *,
    stdin: TextIO,
    stdout: TextIO,
) -> None:
    if args.connection_root is None or args.endpoint is None:
        parser.error("--connection-root and --endpoint are required for this command")
    if args.action == "attach" and (not stdin.isatty() or not stdout.isatty()):
        parser.error("interactive attach requires terminal input and output")


def _validate_application_launch_roots(
    application_id: str,
    host_root: Path,
    application_root: Path,
    *session_roots: Path,
    canonical_error: str,
    missing_error: str,
    overlap_error: str | None = None,
) -> None:
    """Admit canonical deployment paths before acquiring an application owner."""
    from loushang.appservice.continuity import require_application_id

    require_application_id(application_id)
    for path in (host_root, application_root, *session_roots):
        if not isinstance(path, Path) or not path.is_absolute() or path != path.resolve():
            raise ValueError(canonical_error)
    if not host_root.is_dir() or not application_root.parent.is_dir():
        raise ValueError(missing_error)
    if overlap_error is not None and any(
        _overlaps(left, right)
        for left, right in combinations((application_root, *session_roots), 2)
    ):
        raise ValueError(overlap_error)


def validate_managed_application_launch(
    application_id: str, host_root: Path, application_root: Path, session_root: Path,
    store_state_root: Path | None,
) -> None:
    """Admit explicit managed launch facts before opening deployment authority."""
    _validate_application_launch_roots(
        application_id, host_root, application_root, session_root,
        canonical_error="managed application requires canonical paths",
        missing_error="managed Host root and application parent must exist",
    )
    if _overlaps_session_storage(session_root, (application_root,)):
        raise ValueError("managed application state must be separate from Session storage")
    if store_state_root is not None and (
        not store_state_root.is_absolute()
        or store_state_root != store_state_root.resolve()
        or _overlaps(store_state_root, session_root.parent)
        or _overlaps(store_state_root, application_root)
    ):
        raise ValueError("store admission state must be separate from writable application data")


def require_foreground_startup_remaining(started_at: float, *, now: float) -> float:
    remaining = 30 - (now - started_at)
    if not 0 < remaining <= 30:
        raise TimeoutError("hosted_startup_timeout")
    return remaining
