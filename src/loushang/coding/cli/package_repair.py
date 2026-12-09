"""Explicit POSIX operator CLI over the local Coding Product repair SDK."""

from __future__ import annotations

from collections.abc import Sequence
from importlib.metadata import version

from loushang.coding.package.product_runtime import (
    open_coding_package_repair_client,
)
from loushang.harness.cli.package_lifecycle import run_package_repair_operator


def main(argv: Sequence[str] | None = None) -> int:
    return run_package_repair_operator(
        argv,
        product_label="Coding",
        open_client=lambda workspace: open_coding_package_repair_client(
            workspace, runtime_version=version("loushang"),
        ),
    )


if __name__ == "__main__":
    raise SystemExit(main())
