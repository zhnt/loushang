"""Explicit offline Package Store GC for a fenced Coding Product workspace."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from loushang.coding.package.product_runtime import (
    _open_installed_product,
)
from loushang.coding.package.product_worker_posix_gc_history import (
    CodingPosixWorkerGcHistoryAuthority,
)
from loushang.coding.package.product_worker_windows_gc_history import (
    CodingWindowsWorkerGcHistoryAuthority,
)
from loushang.coding.plugin_manager.lifecycle import (
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.cli.package_gc import PackageGcOperator, add_package_gc_commands
from loushang.harness.cli.package_lifecycle import run_package_operator_command

_WINDOWS_CANDIDATE_ROUTE_ADMITTED = True
_GC_OPERATOR = PackageGcOperator(
    repair_actor="coding:package-gc-cli",
    repair_policy="coding:package-gc-repair-v1",
    operation_domain=b"loushang.coding-package-root-gc/v1",
    operation_prefix="coding-package-gc",
)
_operation_identity = _GC_OPERATOR.operation_identity


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="loushang-package-gc")
    parser.add_argument("--workspace", default=".", help="fenced Coding workspace")
    parser.add_argument(
        "--windows-candidate",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--worker-candidates",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    add_package_gc_commands(parser)
    args = parser.parse_args(argv)

    if (
        os.name == "nt"
        and (not args.windows_candidate or not _WINDOWS_CANDIDATE_ROUTE_ADMITTED)
    ) or (
        os.name != "nt"
        and (not sys.platform.startswith("linux") or args.windows_candidate)
    ):
        sys.stderr.write("Coding Package GC refused: package_gc_platform_unsupported\n")
        return 1

    def execute(workspace: Path) -> dict[str, object]:
        lifecycle = resolve_coding_plugin_lifecycle_state_layout(workspace)
        application = _open_installed_product(
            lifecycle,
            workspace=workspace,
            windows_candidate=args.windows_candidate,
            worker_candidates=args.worker_candidates,
        )
        return _GC_OPERATOR.execute_in_application(
            application,
            args,
            posix_history=CodingPosixWorkerGcHistoryAuthority,
            windows_history=CodingWindowsWorkerGcHistoryAuthority,
        )

    return run_package_operator_command(
        args.workspace,
        execute,
        not_directory="Coding workspace must be a directory",
        refused="Coding Package GC refused",
        failure_reason=lambda error: getattr(error, "code", None) or str(error),
    )


if __name__ == "__main__":
    raise SystemExit(main())
