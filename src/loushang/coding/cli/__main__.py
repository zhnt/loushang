"""Console/module entrypoint; application policy lives in its own module."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from loushang.coding.cli.application import run_cli as run_cli
    from loushang.harness.host.product_host import (
        _EarlyCommand,
        _EarlyScreenRun,
        _EarlyScreenWorkspace,
    )


def __getattr__(name: str) -> Any:
    # Historical helper reads remain available; application owns their injection.
    if name.startswith("__"):
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from loushang.coding.cli import application

    value = getattr(application, name)
    if name == "run_cli":
        globals()[name] = value
    return value


def _load_early_routes() -> tuple[_EarlyCommand, _EarlyScreenWorkspace]:
    from loushang.coding.cli.startup_route import (
        early_screen_project_root,
        run_early_apphost_command,
    )

    return run_early_apphost_command, early_screen_project_root


def _load_early_screen() -> _EarlyScreenRun:
    from loushang.coding.cli.screen_startup import run_screen_first_cli

    return run_screen_first_cli


def main(argv: list[str] | tuple[str, ...] | None = None) -> int:
    from loushang.harness.host.product_host import run_product_console

    return run_product_console(
        argv,
        distribution="loushang",
        application_module="loushang.coding.cli.application",
        load_runner=lambda: globals()["run_cli"] if "run_cli" in globals() else __getattr__("run_cli"),
        override_runner=globals().get("run_cli"),
        direct_screen_forms=((), ("--tui",)),
        load_routes=_load_early_routes, load_screen=_load_early_screen,
        interrupted="Interrupted.\n",
    )


if __name__ == "__main__":
    raise SystemExit(main())
