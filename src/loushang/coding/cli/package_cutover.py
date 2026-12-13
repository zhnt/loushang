"""Explicit offline first-B cutover and reviewed old-workspace adoption."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.coding.package import _read_installed_bootstrap
from loushang.harness.cli.package_lifecycle import run_coding_package_cutover_operator

_WINDOWS_CANDIDATE_ROUTE_ADMITTED = True


def main(argv: Sequence[str] | None = None) -> int:
    return run_coding_package_cutover_operator(
        argv, admit_windows_candidate=_WINDOWS_CANDIDATE_ROUTE_ADMITTED,
        load_bootstrap=_read_installed_bootstrap,
    )


if __name__ == "__main__":
    raise SystemExit(main())
