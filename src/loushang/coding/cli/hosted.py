"""Explicit foreground stdio Coding application, separate from default routes."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from typing import TYPE_CHECKING

from loushang.apphost.integrations._foreground_launch import run_foreground_stdio_entry
from loushang.apphost.integrations._foreground_stdio import (
    _InheritedStdioForeground,
    execute_foreground_stdio_command,
)

if TYPE_CHECKING:
    from loushang.coding.hosted.bootstrap import (
        CodingHostedLaunchV1 as CodingHostedLaunchV1,
    )
    from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1


def __getattr__(name: str) -> type[CodingHostedLaunchV1]:
    if name == "CodingHostedLaunchV1":
        from loushang.apphost.integrations._coding_stdio_launch import (
            CodingHostedLaunchV1 as launch_type,
        )

        globals()[name] = launch_type
        return launch_type
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _load_startup() -> tuple[
    Callable[..., CodingHostedContinuityAttemptV1], Callable[[CodingHostedLaunchV1], None],
]:
    from loushang.coding.hosted.bootstrap import (
        create_coding_hosted_attempt,
        prepare_coding_hosted_session_roots,
    )

    return create_coding_hosted_attempt, prepare_coding_hosted_session_roots


_build_stdio_command = partial(_InheritedStdioForeground, _load_startup)


# Keep the installed command's old parser names available without importing
# launch facts until parsing is requested.
def _parse_options(
    argv: Sequence[str] | None, *, allow_discovery: bool,
) -> tuple[CodingHostedLaunchV1, bool, bool, bool]:
    from loushang.apphost.integrations._coding_stdio_launch import (
        parse_coding_stdio_options,
    )

    return parse_coding_stdio_options(argv, allow_discovery=allow_discovery)


def parse_launch(
    argv: Sequence[str] | None = None,
) -> tuple[CodingHostedLaunchV1, bool]:
    from loushang.apphost.integrations._coding_stdio_launch import (
        parse_coding_stdio_launch,
    )

    return parse_coding_stdio_launch(argv)


def main(argv: Sequence[str] | None = None) -> int:
    return run_foreground_stdio_entry(
        argv, parse=partial(_parse_options, allow_discovery=True),
        build_command=_build_stdio_command,
        run_command=execute_foreground_stdio_command,
    )


if __name__ == "__main__":
    raise SystemExit(main())
