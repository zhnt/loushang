"""Explicit installed foreground TUI; no background or default-route activation."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.apphost.integrations._coding_stdio_launch import CodingHostedLaunchV1


def _load_presentation():
    from loushang.harnesstui.mux.launch import bind_foreground_terminal_presentation

    return bind_foreground_terminal_presentation


def _load_launch() -> type[CodingHostedLaunchV1]:
    from loushang.apphost.integrations._coding_stdio_launch import CodingHostedLaunchV1

    return CodingHostedLaunchV1


def main(argv: Sequence[str] | None = None) -> int:
    from loushang.apphost.integrations._foreground_launch import (
        run_foreground_terminal_entry,
    )

    return run_foreground_terminal_entry(
        argv,
        program="loushang-hosted-tui",
        description="Explicit foreground Coding TUI; exit ends its application, never backgrounds it.",
        default_application_id="coding.default", product_id="coding",
        child_module="loushang.coding.cli.hosted",
        load_launch=_load_launch, load_presentation=_load_presentation,
    )


if __name__ == "__main__":
    raise SystemExit(main())
