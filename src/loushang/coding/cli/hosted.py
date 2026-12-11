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

_LAUNCH_EXPORTS = {
    "CodingHostedLaunchV1": "CodingHostedLaunchV1",
    "_parse_options": "parse_coding_stdio_options",
    "parse_launch": "parse_coding_stdio_launch",
}


def __getattr__(name: str) -> Any:
    if target := _LAUNCH_EXPORTS.get(name):
        from loushang.apphost.integrations import _coding_stdio_launch

        value = getattr(_coding_stdio_launch, target)
        globals()[name] = value
        return value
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
