"""Path admission and command-line inputs for explicit foreground launches."""

from __future__ import annotations

from argparse import ArgumentParser, Namespace
from collections.abc import Mapping
from itertools import combinations
from pathlib import Path

from ..managed.paths import _overlaps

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


def require_foreground_startup_remaining(started_at: float, *, now: float) -> float:
    remaining = 30 - (now - started_at)
    if not 0 < remaining <= 30:
        raise TimeoutError("hosted_startup_timeout")
    return remaining
