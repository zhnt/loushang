"""Explicit POSIX operator CLI over the local Coding Product repair SDK."""

from __future__ import annotations

from collections.abc import Sequence
from importlib.metadata import version

from loushang.coding.package.product_repair import (
    CodingPackageRepairActionV1,
    CodingPackageRepairResultV1,
    _perform_coding_package_repair,
    open_coding_package_repair_client,
)
from loushang.coding.package.product_runtime import (
    open_coding_fenced_product_application_owner,
)
from loushang.harness.cli.package_lifecycle import run_package_repair_operator


def main(argv: Sequence[str] | None = None) -> int:
    def perform(
        workspace: str, action: CodingPackageRepairActionV1, operation_id: str
    ) -> CodingPackageRepairResultV1:
        client = open_coding_package_repair_client(
            workspace, runtime_version=version("loushang")
        )
        return _perform_coding_package_repair(
            client,
            action,
            operation_id,
            owner_factory=open_coding_fenced_product_application_owner,
        )

    return run_package_repair_operator(argv, product_label="Coding", perform=perform)


if __name__ == "__main__":
    raise SystemExit(main())
