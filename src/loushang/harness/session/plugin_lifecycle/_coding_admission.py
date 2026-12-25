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
from loushang.harness.plugin_management.ledger import desired_recovery_reads

from ._admission import prepare_admission
from ._coding_lifecycle import build_coding_plugin_lifecycle


def coding_maintenance_lock_path(instance: Path) -> Path:
    """One stable lock path per instance journal across all maintenance owners."""
    key = sha256(os.fsencode(instance)).hexdigest()
    return resolve_platform_paths().cache / "session-maintenance" / key


def recover_coding_admission(layout, *, budget_bytes: int | None = None) -> dict:
    """Prepare a legacy workspace under its maintenance lock.

    Returns the ``prepare_admission`` report. A busy maintenance lock or an
    unverifiable source raises instead of silently granting access.
    """
    with (
        journal_file_lock(
            coding_maintenance_lock_path(layout.instance_runtime),
            "exclusive",
            blocking=False,
        ),
        desired_recovery_reads(layout.desired_state),
    ):
        lifecycle = build_coding_plugin_lifecycle(layout)
        try:
            return prepare_admission(lifecycle, budget_bytes)
        finally:
            lifecycle.release_owned_process_startup_lease()
