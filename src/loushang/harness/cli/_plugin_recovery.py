"""Terminal presentation and lifetime for an exact retained update."""

from __future__ import annotations

import os
import secrets
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.harness.cli._plugin_center import TerminalPackageOutput
from loushang.harness.cli._plugin_selection import terminal_token
from loushang.harness.host.types import HostActionResult
from loushang.harness.package_product._plugin_bootstrap import route_project_package
from loushang.harness.package_product._recovery import RecoveryReport, observe
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_runtime import (
    hold_local_wheel_product_runtime,
)

if TYPE_CHECKING:
    from loushang.harness.cli.package_lifecycle import FencedPackageCliRoutes


def _render(report: RecoveryReport) -> str:
    current = report.current
    key = terminal_token(current.plugin_id)
    lines = [
        f"{key} · {terminal_token(report.desired)} · current {terminal_token(current.plugin_version or 'unknown')} "
        f"· {current.package_content_digest}",
        f"Current release trust · {report.current_trust}",
        "Provisional choices require a retained root and fresh Product admission.",
        "Running Sessions keep their selection. New Sessions use the effective enabled version.",
    ]
    for item in report.entries:
        label = f"{terminal_token(item.version)} · {item.artifact_digest}"
        action = f"/plugins rollback {key} {item.token}" if item.token else f"Unavailable · {item.reason}"
        lines.append(f"{label}\n{action}")
    if not report.entries:
        lines.append("No historical release observed.")
    if report.omitted:
        lines.append(f"{report.omitted} older releases omitted")
    lines.append(f"Check /plugins doctor {key} and /plugins explain OPERATION_ID before retrying.")
    return "\n".join(lines)


def recover(
    routes: FencedPackageCliRoutes, workspace: Path, plugin_id: str, token: str | None, check: Callable[[], None],
) -> HostActionResult:
    output = TerminalPackageOutput()
    try:
        check()
        layout = routes.resolve_layout(workspace)
        if (os.name != "posix" or not routes.management.matches_layout(workspace, layout)
                or not routes.management.fenced_product_exists(layout)):
            return HostActionResult(error_message="Rollback requires a fenced POSIX workspace.")
        check()
        with closing(routes.product_bootstrap.open_installed_application(layout, workspace=workspace)) as app:
            owner = app.runtime_owner.product_owner
            if not isinstance(owner, PosixLocalWheelProductSessionOwner):
                raise ValueError("Unsupported Product")
            report = observe(owner, plugin_id, token)
            if token is None:
                return HostActionResult(status_message=_render(report))
            target, = (item for item in report.entries if item.token == token)
            check()
            owner.epoch_runtime.assert_current()
            operation = f"{routes.operation_prefix}tui-update:{secrets.token_hex(16)}"
            source = target.revision.package_source_identity
            owner.gc_bindings.anchor_update(
                operation_id=operation, source_identity=source, plugin_id=plugin_id,
                expected_inventory_revision=report.inventory_revision, expected_package_revision=report.current,
            )
            with hold_local_wheel_product_runtime(
                owner, product_id=routes.product_id, session_id=f"{routes.operation_prefix}tui:{secrets.token_hex(16)}",
            ) as runtime:
                check()
                output.started(operation)
                outcome = route_project_package(
                    runtime, operation_id=operation, action="update", source=source, entrypoint="session",
                )
            record = outcome.record
            if not outcome.handled or record is None:
                return output.incomplete()
            if record.lifecycle == "failed":
                management = routes.management.bind_fenced_owner(layout, check)
                output.package_failure(operation, record.failure_code or "package_operation_failed",
                                       management.observe_package_change_failure(operation))
            else:
                output.package_success("update", target, record)
    except Exception:
        if output.operation_id is None:
            return HostActionResult(error_message=(
                f"Rollback unavailable or stale. Check /plugins doctor {plugin_id} and /plugins rollbacks {plugin_id}."
            ))
        return output.incomplete()
    return output.result or output.incomplete()
