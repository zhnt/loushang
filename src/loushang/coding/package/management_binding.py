"""One-shot Coding CLI ports bound to the current fenced B management owners."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.harness.cli.plugin_management import PluginManagementCliProfile
from loushang.harness.package_product._application_runtime import (
    FencedProductManagementApplication,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists as coding_fenced_product_exists,
)
from loushang.harness.package_product._coding_posix_private_archive import (
    CodingArchPrivateDataBackupReadSource,
)
from loushang.harness.package_product._coding_product_state import (
    open_coding_package_product_state,
)
from loushang.harness.plugin_management import PluginBackupRetentionProjectionSourcePort
from loushang.harness.plugin_management.desired_command import (
    PluginDesiredCommandAuthorityV1,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)

from .product_runtime import _SOURCE_CATALOGS

CODING_CLI_MANAGEMENT_ACTOR_ID = "coding:cli"
CODING_CLI_MANAGEMENT_POLICY_REVISION = "coding-plugin-management-cli-v1"

_coding_cli_profile = partial(
    PluginManagementCliProfile,
    product_id=CODING_PRODUCT_ID,
    installation_scope="workspace",
    actor_id=CODING_CLI_MANAGEMENT_ACTOR_ID,
    policy_revision=CODING_CLI_MANAGEMENT_POLICY_REVISION,
)


def _coding_cli_desired_authority(scope_id: str) -> PluginDesiredCommandAuthorityV1:
    return _coding_cli_profile(scope_id=scope_id).desired_authority()


@dataclass(frozen=True, slots=True)
class _ProductCliOwner(FencedProductManagementApplication[CodingPluginLifecycleStateLayout]):
    layout: CodingPluginLifecycleStateLayout
    workspace_guard: Callable[[], None] | None = None

    _source_catalogs = _SOURCE_CATALOGS
    _open_product_state = staticmethod(open_coding_package_product_state)

    def _backup_retention(
        self, runtime: PackageProductPosixFencedRuntimeOwner
    ) -> PluginBackupRetentionProjectionSourcePort:
        return CodingArchPrivateDataBackupReadSource(self.layout, runtime)


__all__ = [
    "CODING_CLI_MANAGEMENT_ACTOR_ID",
    "CODING_CLI_MANAGEMENT_POLICY_REVISION",
    "coding_fenced_product_exists",
]
