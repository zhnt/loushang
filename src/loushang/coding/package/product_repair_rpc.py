"""Coding-only RPC binding for exact fenced Product Package repair."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.harness.host.rpc.commands.package_repair import (
    PackageRepairRpcClientBinding,
)

from .product_repair import (
    CodingPackageRepairClientV1,
    CodingPackageRepairResultV1,
    open_coding_package_repair_client,
)


@dataclass(frozen=True, slots=True)
class CodingPackageRepairRpcClientV1(PackageRepairRpcClientBinding[CodingPackageRepairResultV1]):
    local: CodingPackageRepairClientV1
    _product_id = CODING_PRODUCT_ID

    async def perform(
        self, action: str, operation_id: str,
    ) -> CodingPackageRepairResultV1:
        return await PackageRepairRpcClientBinding.perform(self, action, operation_id)


def bind_coding_package_repair_rpc_client(
    cwd: str | Path,
) -> CodingPackageRepairRpcClientV1:
    return CodingPackageRepairRpcClientV1(
        local=open_coding_package_repair_client(cwd)
    )


__all__ = [
    "CodingPackageRepairRpcClientV1",
    "bind_coding_package_repair_rpc_client",
]
