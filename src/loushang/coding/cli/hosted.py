"""Explicit foreground stdio Coding application, separate from default routes."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from typing import TYPE_CHECKING, Any

from loushang.apphost.integrations._foreground_launch import run_foreground_stdio_entry
from loushang.apphost.integrations._foreground_stdio import (
    _InheritedStdioForeground,
    execute_foreground_stdio_command,
)

if TYPE_CHECKING:
    from loushang.apphost.integrations._coding_stdio_launch import (
        CodingHostedLaunchV1 as CodingHostedLaunchV1,
    )
    from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1

_LAUNCH_OWNER = "loushang.apphost.integrations._coding_stdio_launch"
_LAUNCH_EXPORTS: dict[str, str | tuple[str, str]] = {
    "CodingHostedLaunchV1": _LAUNCH_OWNER,
    "parse_launch": (_LAUNCH_OWNER, "parse_coding_stdio_launch"),
}


def __getattr__(name: str) -> Any:
    from loushang.harness.sdk_surface import resolve_sdk_export

    return resolve_sdk_export(name, _LAUNCH_EXPORTS, globals())


def _load_startup() -> tuple[
    Callable[..., CodingHostedContinuityAttemptV1], Callable[[CodingHostedLaunchV1], None],
]:
    from loushang.apphost.integrations._coding_stdio_launch import (
        prepare_coding_hosted_session_roots,
    )
    from loushang.coding.hosted.bootstrap import create_coding_hosted_attempt

    return create_coding_hosted_attempt, prepare_coding_hosted_session_roots


_build_stdio_command = partial(_InheritedStdioForeground, _load_startup)


def main(argv: Sequence[str] | None = None) -> int:
    from loushang.apphost.integrations._coding_stdio_launch import (
        parse_coding_stdio_options,
    )

    return run_foreground_stdio_entry(
        argv, parse=partial(parse_coding_stdio_options, allow_discovery=True),
        build_command=_build_stdio_command,
        run_command=execute_foreground_stdio_command,
    )


if __name__ == "__main__":
    raise SystemExit(main())
