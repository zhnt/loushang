"""Explicit offline Package Store GC for a fenced Coding Product workspace."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP
from loushang.harness.cli.package_gc import PackageGcOperator
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)

_WINDOWS_CANDIDATE_ROUTE_ADMITTED = True
_GC_OPERATOR = PackageGcOperator(
    repair_actor="coding:package-gc-cli",
    repair_policy="coding:package-gc-repair-v1",
    operation_domain=b"loushang.coding-package-root-gc/v1",
    operation_prefix="coding-package-gc",
)


def main(argv: Sequence[str] | None = None) -> int:
    return _GC_OPERATOR.run(
        argv,
        product_label="Coding",
        admit_windows_candidate=_WINDOWS_CANDIDATE_ROUTE_ADMITTED,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        product_bootstrap=_FRESH_BOOTSTRAP,
    )


if __name__ == "__main__":
    raise SystemExit(main())
