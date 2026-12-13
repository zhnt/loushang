"""Explicit POSIX operator CLI over the local Coding Product repair SDK."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.harness.cli.package_lifecycle import run_package_repair_operator


def _load_client_opener():
    from loushang.coding.package.product_runtime import (
        _open_installed_package_repair_client,
    )

    return _open_installed_package_repair_client


def main(argv: Sequence[str] | None = None) -> int:
    return run_package_repair_operator(argv, product_label="Coding", load_client_opener=_load_client_opener)


if __name__ == "__main__":
    raise SystemExit(main())
