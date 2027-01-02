"""Console/module entrypoint; application policy lives in its own module."""

from __future__ import annotations

import sys
from functools import partial
from typing import TYPE_CHECKING, Any

from loushang.coding.cli import _load_screen_first_runner
from loushang.harness.host.product_host import (
    run_product_console_entry,
    run_product_console_main,
)

if TYPE_CHECKING:
    from loushang.coding.cli.application import run_cli as run_cli
    from loushang.harness.host.product_host import (
        _EarlyCommand,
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


def _read_version() -> str:
    from loushang.foundation.observability.identity import installed_package_version

    return installed_package_version("loushang")


_run_entry = partial(
    run_product_console_entry,
    application_module="loushang.coding.cli.application",
    read_runner_override=lambda: globals().get("run_cli"),
    read_version=_read_version,
    load_runner=lambda: globals()["run_cli"] if "run_cli" in globals() else __getattr__("run_cli"),
    direct_screen_forms=((), ("--tui",)),
    load_routes=_load_early_routes,
    load_screen=_load_screen_first_runner,
)


def main(argv: list[str] | tuple[str, ...] | None = None) -> int:
    values = sys.argv[1:] if argv is None else argv
    if values and values[0] == "--session-maintenance":
        from loushang.coding.cli.startup_route import run_session_maintenance

        return run_product_console_main(values[1:], run_entry=run_session_maintenance)
    return run_product_console_main(values, run_entry=_run_entry)


if __name__ == "__main__":
    raise SystemExit(main())
