"""Narrow one-shot Coding CLI operations over an explicitly fenced Product."""

from __future__ import annotations

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.harness.cli.package_lifecycle import FencedPackageCliRoutes
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)

from .management_binding import (
    _coding_cli_desired_authority,
    _ProductCliOwner,
)
from .product_runtime import (
    _open_installed_product,
    admit_coding_external_data_wheel,
)

_PACKAGE_OPERATION_PREFIX = "coding-external-"
_PACKAGE_RUNTIME_PREFIX = "coding-external-cli:"
_REMOVAL_MAX_ATTEMPTS = 32
_REMOVAL_ID_DOMAIN = "coding:uninstall:"

CODING_FENCED_CLI_ROUTES: FencedPackageCliRoutes[CodingPluginLifecycleStateLayout] = FencedPackageCliRoutes(
    product_id=CODING_PRODUCT_ID,
    admit_source=lambda layout, source: admit_coding_external_data_wheel(layout, source=source),
    open_application=lambda layout, workspace: _open_installed_product(layout, workspace=workspace),
    open_management=_ProductCliOwner,
    removal_authority=_coding_cli_desired_authority,
    operation_prefix=_PACKAGE_OPERATION_PREFIX,
    runtime_prefix=_PACKAGE_RUNTIME_PREFIX,
    removal_namespace=_REMOVAL_ID_DOMAIN,
    removal_max_attempts=_REMOVAL_MAX_ATTEMPTS,
    program="loushang",
    repair_program="loushang-package-repair",
    gc_program="loushang-package-gc",
)
