"""Route explicit commands and ordinary screens before application startup."""

from __future__ import annotations

from functools import partial

from loushang.coding.cli.apphost import extract_apphost_argv, run_coding_apphost_command
from loushang.coding.cli.args import (
    parse_args,
    plugin_management_option_requested,
    removed_legacy_resource_option,
)
from loushang.harness.cli.launch import (
    method_work_cli_launch_plan as _cli_launch_plan,
)
from loushang.harness.cli.launch import (
    resolve_screen_startup_workspace,
)
from loushang.harness.cli.parser import bind_early_root_command

run_early_apphost_command = bind_early_root_command(
    extract_apphost_argv, run_coding_apphost_command,
    removed_option=removed_legacy_resource_option,
    management_requested=plugin_management_option_requested,
)


early_screen_project_root = partial(
    resolve_screen_startup_workspace,
    parse=partial(parse_args, allow_unknown=True), launch_plan=_cli_launch_plan,
    removed_option=removed_legacy_resource_option,
)


async def run_session_maintenance(argv: list[str] | tuple[str, ...]) -> int:
    """Run an explicit console operation without starting a screen or a Session."""
    from loushang.coding.cli.session_maintenance import main

    return main(argv)
