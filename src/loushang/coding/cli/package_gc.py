"""Explicit offline Package Store GC for a fenced Coding Product workspace."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from loushang.coding.package.product_runtime import (
    CodingFencedProductApplicationOwner,
    _open_installed_product,
)
from loushang.harness.cli.package_gc import PackageGcOperator
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerGcHistoryAuthority,
)
from loushang.harness.package_product._linux_worker_history import (
    CodingPosixWorkerGcHistoryAuthority,
)

_WINDOWS_CANDIDATE_ROUTE_ADMITTED = True
_GC_OPERATOR = PackageGcOperator(
    repair_actor="coding:package-gc-cli",
    repair_policy="coding:package-gc-repair-v1",
    operation_domain=b"loushang.coding-package-root-gc/v1",
    operation_prefix="coding-package-gc",
)
_operation_identity = _GC_OPERATOR.operation_identity


def _open_application(
    workspace: Path, windows_candidate: bool, worker_candidates: bool,
) -> CodingFencedProductApplicationOwner:
    return _open_installed_product(
        resolve_coding_plugin_lifecycle_state_layout(workspace),
        workspace=workspace,
        windows_candidate=windows_candidate,
        worker_candidates=worker_candidates,
    )


def main(argv: Sequence[str] | None = None) -> int:
    return _GC_OPERATOR.run(
        argv,
        product_label="Coding",
        admit_windows_candidate=_WINDOWS_CANDIDATE_ROUTE_ADMITTED,
        open_application=_open_application,
        posix_history=CodingPosixWorkerGcHistoryAuthority,
        windows_history=CodingWindowsWorkerGcHistoryAuthority,
    )


if __name__ == "__main__":
    raise SystemExit(main())
