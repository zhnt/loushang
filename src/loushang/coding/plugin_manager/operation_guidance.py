"""Path-free Coding repair hints derived from exact operation owner evidence."""

from __future__ import annotations

import shlex
from functools import partial

from loushang.harness.plugin_management.operation_explanation import (
    is_repair_operation_id,
    resolve_plugin_operation_repair_command,
)


def coding_desired_repair_command(actor_id: str, operation_id: str) -> str | None:
    if not is_repair_operation_id(operation_id):
        return None
    if actor_id == "coding:cli":
        return "loushang --repair-plugin-desired-operation " + shlex.quote(
            operation_id
        )
    if actor_id == "coding:tui" and " " not in operation_id:
        return "/plugins repair " + operation_id
    return None


_coding_operation_repair_command = partial(
    resolve_plugin_operation_repair_command,
    desired_command=coding_desired_repair_command,
    package_actor_id="product:coding",
    handoff_command=lambda operation_id: (
        "loushang-package-repair repair-handoff " + shlex.quote(operation_id)
    ),
    invalid_identity="Coding Plugin operation guidance identity is invalid",
)


def project_coding_plugin_operation_guidance(
    document: dict[str, object],
) -> dict[str, object]:
    """Keep A1/A2 repair routes bound to their originating actor and owner."""

    repair = _coding_operation_repair_command(document)
    return {**document, "repairCommand": repair}


__all__ = [
    "coding_desired_repair_command",
    "project_coding_plugin_operation_guidance",
]
