"""Narrow one-shot Coding CLI operations over an explicitly fenced Product."""

from __future__ import annotations

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.harness.cli.package_lifecycle import FencedPackageCliRoutes
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_product_state import (
    CodingFencedProductManagementApplication,
)

from .management_binding import (
    _coding_cli_profile,
    coding_fenced_product_exists,
)
from .product_runtime import _FRESH_BOOTSTRAP

_PACKAGE_OPERATION_PREFIX = "coding-external-"
_PACKAGE_RUNTIME_PREFIX = "coding-external-cli:"
_REMOVAL_MAX_ATTEMPTS = 32
_REMOVAL_ID_DOMAIN = "coding:uninstall:"

CODING_FENCED_CLI_ROUTES: FencedPackageCliRoutes[CodingPluginLifecycleStateLayout] = FencedPackageCliRoutes(
    product_id=CODING_PRODUCT_ID,
    product_bootstrap=_FRESH_BOOTSTRAP,
    open_management=CodingFencedProductManagementApplication,
    resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
    is_fenced=coding_fenced_product_exists,
    management_profile=_coding_cli_profile,
    operation_prefix=_PACKAGE_OPERATION_PREFIX,
    runtime_prefix=_PACKAGE_RUNTIME_PREFIX,
    removal_namespace=_REMOVAL_ID_DOMAIN,
    removal_max_attempts=_REMOVAL_MAX_ATTEMPTS,
    program="loushang",
    repair_program="loushang-package-repair",
    gc_program="loushang-package-gc",
)
