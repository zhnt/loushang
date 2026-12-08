"""Local Coding management SDK for exact fenced Product Package repair.

The author SDK does not import this module. Each call opens one admitted
Product runtime and closes its lease after the selected owner action.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

from loushang.harness.package_product._application_runtime import (
    CodingPackageRepairError as CodingPackageRepairError,
)
from loushang.harness.package_product._application_runtime import (
    CodingPackageRepairResultV1 as CodingPackageRepairResultV1,
)
from loushang.harness.package_product._application_runtime import (
    FencedPackageRepairClient,
    open_workspace_package_repair_client,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeRequestV1 as PackageProductRuntimeRequestV1,
)
from loushang.harness.resources.packages.product_contract import (
    PACKAGE_REPAIR_ACTIONS_V1 as CODING_PACKAGE_REPAIR_ACTIONS_V1,
)
from loushang.harness.resources.packages.product_contract import (
    PACKAGE_REPAIR_INSPECTIONS_V1 as CODING_PACKAGE_REPAIR_INSPECTIONS_V1,
)
from loushang.harness.resources.packages.product_contract import (
    PackageRepairActionV1 as CodingPackageRepairActionV1,
)
from loushang.harness.resources.packages.product_contract import (
    PackageRepairResultV1 as PackageRepairResultV1,
)

from .product_runtime import (
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH as CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
)
from .product_runtime import open_coding_fenced_product_application_owner

_MAX_SOURCE_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class CodingPackageRepairClientV1(
    FencedPackageRepairClient[CodingPluginLifecycleStateLayout, CodingPackageRepairResultV1]
):
    layout: CodingPluginLifecycleStateLayout
    _product_id = "coding"
    _max_source_bytes = _MAX_SOURCE_BYTES
    _result_type = CodingPackageRepairResultV1
    _error_type = CodingPackageRepairError
    _runtime_protocol_epoch = CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH
    _open_application = staticmethod(
        lambda layout, **options: open_coding_fenced_product_application_owner(layout, **options)
    )

    def perform(
        self, action: CodingPackageRepairActionV1, operation_id: str
    ) -> CodingPackageRepairResultV1:
        return FencedPackageRepairClient.perform(self, action, operation_id)

    async def aperform(
        self, action: CodingPackageRepairActionV1, operation_id: str
    ) -> CodingPackageRepairResultV1:
        if not isinstance(self, CodingPackageRepairClientV1):
            raise TypeError("Coding Package repair client is required")
        return await FencedPackageRepairClient.aperform(self, action, operation_id)


def open_coding_package_repair_client(
    workspace: str | Path, *, runtime_version: str | None = None
) -> CodingPackageRepairClientV1:
    return open_workspace_package_repair_client(
        workspace, resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        make_client=CodingPackageRepairClientV1, runtime_version=runtime_version,
        installed_version=lambda: version("loushang"), error_type=CodingPackageRepairError,
    )


__all__ = [
    "CODING_PACKAGE_REPAIR_ACTIONS_V1",
    "CODING_PACKAGE_REPAIR_INSPECTIONS_V1",
    "CodingPackageRepairActionV1",
    "CodingPackageRepairClientV1",
    "CodingPackageRepairError",
    "CodingPackageRepairResultV1",
    "open_coding_package_repair_client",
]
