"""Public Plugin operation repair guidance and support evidence."""

from __future__ import annotations

from loushang.harness.plugin_management.queries.operation_explanation import (
    render_desired_operation_repair,
    resolve_plugin_operation_repair_command,
)
from loushang.harness.plugin_management.queries.support_evidence import (
    project_plugin_support_evidence,
)
from loushang.harness.sdk_surface import _restore_module_identities

__all__ = [
    "project_plugin_support_evidence",
    "render_desired_operation_repair",
    "resolve_plugin_operation_repair_command",
]


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.operation_guidance"
)
