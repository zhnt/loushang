"""Explicit POSIX operator CLI over the local Coding Product repair SDK."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.coding.package.product_runtime import (
    _FRESH_BOOTSTRAP,
    open_coding_package_repair_client,
)
from loushang.harness.cli.package_lifecycle import run_package_repair_operator


def main(argv: Sequence[str] | None = None) -> int:
    return run_package_repair_operator(
        argv, product_bootstrap=_FRESH_BOOTSTRAP, open_client=open_coding_package_repair_client,
    )


if __name__ == "__main__":
    raise SystemExit(main())
