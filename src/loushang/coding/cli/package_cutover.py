"""Explicit offline first-B cutover and reviewed old-workspace adoption."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.harness.cli.package_lifecycle import (
    bind_coding_package_cutover_operations,
    run_coding_package_cutover_operator,
)

_WINDOWS_CANDIDATE_ROUTE_ADMITTED = True


def _load_cutover_operations():
    from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP

    return bind_coding_package_cutover_operations(bootstrap=_FRESH_BOOTSTRAP)


def main(argv: Sequence[str] | None = None) -> int:
    return run_coding_package_cutover_operator(
        argv, admit_windows_candidate=_WINDOWS_CANDIDATE_ROUTE_ADMITTED,
        load_operations=_load_cutover_operations,
    )


if __name__ == "__main__":
    raise SystemExit(main())
