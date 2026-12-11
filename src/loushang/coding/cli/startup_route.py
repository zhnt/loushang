"""Route explicit commands and ordinary screens before application startup."""

from __future__ import annotations

from functools import partial

from loushang.coding.cli.apphost import extract_apphost_argv, run_coding_apphost_command
from loushang.coding.cli.args import (
    CliArgs,
    parse_args,
    plugin_management_option_requested,
    removed_legacy_resource_option,
)
from loushang.harness.cli.launch import (
    AgentCliLaunchOverlay,
    CliLaunchPlan,
    agent_cli_launch_plan,
    resolve_screen_startup_workspace,
)
from loushang.harness.cli.launch import (
    screen_startup_eligible as screen_startup_eligible,
)
from loushang.harness.cli.parser import bind_early_root_command

run_early_apphost_command = bind_early_root_command(
    extract_apphost_argv, run_coding_apphost_command,
    removed_option=removed_legacy_resource_option,
    management_requested=plugin_management_option_requested,
)


def _cli_launch_plan(args: CliArgs) -> CliLaunchPlan:
    return agent_cli_launch_plan(args, overlay=AgentCliLaunchOverlay.method_work(args))


early_screen_project_root = partial(
    resolve_screen_startup_workspace,
    parse=partial(parse_args, allow_unknown=True), launch_plan=_cli_launch_plan,
    removed_option=removed_legacy_resource_option,
)


def load_screen_runner():
    from loushang.coding.cli.screen_startup import run_screen_first_cli

    return run_screen_first_cli
