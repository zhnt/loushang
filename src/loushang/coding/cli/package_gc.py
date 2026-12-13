"""Explicit offline Package Store GC for a fenced Coding Product workspace."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.coding.package import _read_installed_bootstrap
from loushang.harness.cli.package_gc import CODING_PACKAGE_GC_OPERATOR as _GC_OPERATOR

_WINDOWS_CANDIDATE_ROUTE_ADMITTED = True


def main(argv: Sequence[str] | None = None) -> int:
    return _GC_OPERATOR.run(
        argv,
        admit_windows_candidate=_WINDOWS_CANDIDATE_ROUTE_ADMITTED,
        product_label="Coding", load_bootstrap=_read_installed_bootstrap,
    )


if __name__ == "__main__":
    raise SystemExit(main())
