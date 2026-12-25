"""Automatic legacy admission recovery for a Coding workspace.

The interactive startup and the explicit ``--session-maintenance`` console share
one authority here: the exclusive maintenance lock keyed by the instance
journal path, and the existing ``prepare_admission`` protocol. The observation
itself never grants Plugin access; actual acquisition still rechecks every
source under its normal locks.
"""

from __future__ import annotations

import os
from hashlib import sha256
from pathlib import Path

from loushang.foundation.platform_paths import resolve_platform_paths
from loushang.harness.journal import journal_file_lock
from loushang.harness.journal._lookup import require_prepared_if_missing
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    coding_fenced_product_exists,
)
from loushang.harness.plugin_management.ledger import desired_recovery_reads

from ._admission import (
    admission_read_scope,
    admission_status,
    legacy_admission_pending,
    prepare_admission,
)
from ._coding_lifecycle import build_coding_plugin_lifecycle


def coding_maintenance_lock_path(instance: Path) -> Path:
    """One stable lock path per instance journal across all maintenance owners."""
    key = sha256(os.fsencode(instance)).hexdigest()
    return resolve_platform_paths().cache / "session-maintenance" / key


def coding_admission_pending(layout: CodingPluginLifecycleStateLayout) -> bool:
    """Coordinate one automatic repair before interactive publication."""
    if coding_fenced_product_exists(layout) or not legacy_admission_pending(layout):
        return False
    try:
        with admission_read_scope(interactive=False):
            report = recover_coding_admission(layout, automatic=True)
        # Re-arm the outer scope even when a competing owner did the work.
        return (
            not report["complete"]
            or not layout.instance_runtime.is_file()
            or coding_fenced_product_exists(layout)
            or legacy_admission_pending(layout)
        )
    except (OSError, RuntimeError, ValueError):
        return True


def recover_coding_admission(
    layout: CodingPluginLifecycleStateLayout,
    *,
    budget_bytes: int | None = None,
    automatic: bool = False,
) -> dict:
    """Prepare a legacy workspace under its maintenance lock.

    Returns the ``prepare_admission`` report. A busy maintenance lock or an
    unverifiable source raises instead of silently granting access.
    """
    with journal_file_lock(
        coding_maintenance_lock_path(layout.instance_runtime),
        "exclusive",
        blocking=False,
    ):
        if coding_fenced_product_exists(layout):
            raise RuntimeError("Product fence present, legacy maintenance refused")
        if not layout.instance_runtime.is_file():
            raise RuntimeError("Legacy instance journal missing during maintenance")
        if automatic:
            status = admission_status(layout)
            if status["complete"]:
                return status
            # A missing earlier projection may have stopped preflight before
            # migration. Do not replace sealed history with an empty binding.
            migration = status["journals"]["migration"]["state"]
            if migration in {"busy", "unavailable", "unsettled", "invalid"}:
                raise RuntimeError("Cannot verify legacy migration checkpoint")
            if migration in {"current", "stale"}:
                require_prepared_if_missing(layout.enablement_migration)
        with desired_recovery_reads(layout.desired_state):
            lifecycle = build_coding_plugin_lifecycle(layout)
            try:
                return prepare_admission(lifecycle, budget_bytes)
            finally:
                lifecycle.release_owned_process_startup_lease()
