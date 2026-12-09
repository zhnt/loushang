"""One-shot Coding CLI ports bound to the current fenced B management owners."""

from __future__ import annotations

from functools import partial

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.harness.cli.plugin_management import PluginManagementCliProfile
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists as coding_fenced_product_exists,
)
from loushang.harness.package_product._coding_product_state import (
    CodingFencedProductManagementApplication as _ProductCliOwner,  # noqa: F401
)

CODING_CLI_MANAGEMENT_ACTOR_ID = "coding:cli"
CODING_CLI_MANAGEMENT_POLICY_REVISION = "coding-plugin-management-cli-v1"

_coding_cli_profile = partial(
    PluginManagementCliProfile,
    product_id=CODING_PRODUCT_ID,
    installation_scope="workspace",
    actor_id=CODING_CLI_MANAGEMENT_ACTOR_ID,
    policy_revision=CODING_CLI_MANAGEMENT_POLICY_REVISION,
)


__all__ = [
    "CODING_CLI_MANAGEMENT_ACTOR_ID",
    "CODING_CLI_MANAGEMENT_POLICY_REVISION",
    "coding_fenced_product_exists",
]
