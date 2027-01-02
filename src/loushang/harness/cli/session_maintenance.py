"""Explicit pre-fence admission maintenance, independent of the interactive startup."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from loushang.harness.journal import JournalLockUnavailable
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.session.plugin_lifecycle._admission import (
    admission_status,
)
from loushang.harness.session.plugin_lifecycle._coding_admission import (
    coding_maintenance_lock_path,
    recover_coding_admission,
)

# Historical name kept for existing scripts and probes.
maintenance_lock_path = coding_maintenance_lock_path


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
            report = recover_coding_admission(layout, budget_bytes=args.budget_bytes)
    except JournalLockUnavailable:
        parser.error("Maintenance lock busy, retry this page")
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report))
    return 0
