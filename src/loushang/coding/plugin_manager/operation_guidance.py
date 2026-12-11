"""Path-free Coding repair hints derived from exact operation owner evidence."""

from __future__ import annotations

import shlex
from functools import partial

from loushang.harness.plugin_management.operation_explanation import (
    project_plugin_operation_guidance,
    render_desired_operation_repair,
    resolve_plugin_operation_repair_command,
)

coding_desired_repair_command = partial(
    render_desired_operation_repair,
    cli_actor="coding:cli",
    tui_actor="coding:tui",
    cli_command="loushang --repair-plugin-desired-operation",
    tui_command="/plugins repair",
)


_coding_operation_repair_command = partial(
    resolve_plugin_operation_repair_command,
    desired_command=coding_desired_repair_command,
    package_actor_id="product:coding",
    handoff_command=lambda operation_id: (
        "loushang-package-repair repair-handoff " + shlex.quote(operation_id)
    ),
    invalid_identity="Coding Plugin operation guidance identity is invalid",
)


project_coding_plugin_operation_guidance = partial(
    project_plugin_operation_guidance, repair_command=_coding_operation_repair_command,
)


__all__ = [
    "coding_desired_repair_command",
    "project_coding_plugin_operation_guidance",
]
