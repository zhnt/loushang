"""Route explicit commands and ordinary screens before application startup."""

from __future__ import annotations

from pathlib import Path
from typing import TextIO

from loushang.coding.cli.args import (
    CliArgs,
    package_mutation_option_requested,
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


async def run_early_apphost_command(
    argv: tuple[str, ...], *, stdout: TextIO, stderr: TextIO
) -> int | None:
    """Dispatch an explicit AppHost command when no earlier option takes precedence."""
    from loushang.coding.cli.apphost import (
        extract_apphost_argv,
        run_coding_apphost_command,
    )

    apphost_argv = extract_apphost_argv(argv)
    if (
        apphost_argv is None
        or removed_legacy_resource_option(argv) is not None
        or package_mutation_option_requested(argv)
        or plugin_management_option_requested(argv)
    ):
        return None
    return await run_coding_apphost_command(apphost_argv, stdout=stdout, stderr=stderr)


def _cli_launch_plan(args: CliArgs) -> CliLaunchPlan:
    product_command_operation = any(
        (
            args.list_methods,
            args.show_method is not None,
            args.show_method_plan is not None,
            args.work_log_inspect is not None,
        )
    )
    product_structured_operation = any(
        (
            args.list_methods and args.list_methods_format == "json",
            args.show_method is not None and args.show_method_format == "json",
            args.show_method_plan is not None
            and args.show_method_plan_format == "json",
        )
    )
    return agent_cli_launch_plan(
        args,
        overlay=AgentCliLaunchOverlay(
            workflow_requested=args.prompt_steps is not None,
            work_log_requested=args.work_log is not None,
            method_requested=args.method is not None,
            method_disabled=args.no_method,
            command_operation=product_command_operation,
            structured_operation_output=product_structured_operation,
        ),
    )


def early_screen_project_root(
    argv: tuple[str, ...], *, stdin: TextIO, stdout: TextIO, cwd: str | Path | None = None
) -> Path | None:
    """Probe the Coding grammar before opening a conversation screen."""

    def parse(argv: tuple[str, ...]) -> CliArgs | None:
        if removed_legacy_resource_option(argv) is not None:
            return None
        return parse_args(argv, allow_unknown=True)

    return resolve_screen_startup_workspace(
        argv, parse=parse, launch_plan=_cli_launch_plan, stdin=stdin, stdout=stdout, cwd=cwd
    )
