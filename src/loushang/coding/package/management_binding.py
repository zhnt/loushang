"""One-shot Coding CLI ports bound to the current fenced B management owners."""

from loushang.harness.cli._coding_plugin_management import (
    CODING_CLI_MANAGEMENT_ACTOR_ID,
    CODING_CLI_MANAGEMENT_POLICY_REVISION,
)
from loushang.harness.cli._coding_plugin_management import (
    _coding_cli_profile as _coding_cli_profile,
)
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists as coding_fenced_product_exists,
)
from loushang.harness.package_product._coding_product_state import (
    CodingFencedProductManagementApplication as _ProductCliOwner,  # noqa: F401
)

__all__ = [
    "CODING_CLI_MANAGEMENT_ACTOR_ID",
    "CODING_CLI_MANAGEMENT_POLICY_REVISION",
    "coding_fenced_product_exists",
]
