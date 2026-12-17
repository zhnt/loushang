"""Explicit pre-fence admission maintenance, independent of the interactive startup."""

from __future__ import annotations

import argparse
import json
import os
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path

from loushang.foundation.platform_paths import resolve_platform_paths
from loushang.harness.journal import JournalLockUnavailable, journal_file_lock
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.session.plugin_lifecycle._admission import (
    admission_status,
    prepare_admission,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_lifecycle,
)


def maintenance_lock_path(instance: Path) -> Path:
    key = sha256(os.fsencode(instance)).hexdigest()
    return resolve_platform_paths().cache / "session-maintenance" / key


def run_coding_session_maintenance(argv: Sequence[str] | None) -> int:
    parser = argparse.ArgumentParser(
        prog="loushang --session-maintenance",
        description="Inspect or prepare plugin state outside Session startup.",
        allow_abbrev=False,
    )
    parser.add_argument("action", choices=("status", "prepare"))
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument(
        "--budget-bytes", type=int, help="Stop after one instance journal page"
    )
    args = parser.parse_args(argv)
    if args.budget_bytes is not None and (
        args.action != "prepare" or args.budget_bytes <= 0
    ):
        parser.error("Only prepare accepts a positive byte budget")
    try:
        workspace = args.workspace.resolve(strict=True)
        layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
        if coding_fenced_product_exists(layout):
            parser.error("Product fence present, legacy maintenance refused")
        if not workspace.is_dir() or not layout.instance_runtime.is_file():
            parser.error(
                "Expected an existing managed workspace with a legacy instance journal"
            )
        if args.action == "status":
            report = admission_status(layout)
        else:
            with journal_file_lock(
                maintenance_lock_path(layout.instance_runtime),
                "exclusive",
                blocking=False,
            ):
                lifecycle = build_coding_plugin_lifecycle(layout)
                try:
                    report = prepare_admission(lifecycle, args.budget_bytes)
                finally:
                    lifecycle.release_owned_process_startup_lease()
    except JournalLockUnavailable:
        parser.error("Maintenance lock busy, retry this page")
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report))
    return 0
