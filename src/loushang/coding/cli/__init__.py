"""CLI grammar exports without eager application/runtime imports."""

from typing import TYPE_CHECKING
from typing import Any as _Any

if TYPE_CHECKING:
    from loushang.coding.cli.args import CliArgs as CliArgs
    from loushang.coding.cli.args import parse_args as parse_args
    from loushang.harness.host.product_host import _EarlyScreenRun

_EXPORTS = dict.fromkeys(("CliArgs", "parse_args"), "loushang.coding.cli.args")
__all__ = list(_EXPORTS)


def _load_screen_first_runner() -> "_EarlyScreenRun":
    from loushang.coding.cli.screen_startup import run_screen_first_cli

    return run_screen_first_cli


def __getattr__(name: str) -> _Any:
    if name not in _EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from loushang.harness.sdk_surface import resolve_sdk_export

    return resolve_sdk_export(name, _EXPORTS, globals())


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
