"""Narrow one-shot Coding CLI operations over an explicitly fenced Product."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial as partial
from hashlib import sha256 as sha256
from pathlib import Path
from typing import Literal, TextIO

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.cli.package_lifecycle import (
    FencedPackageCliRoutes,
)
from loushang.harness.cli.package_lifecycle import (
    FencedPackageOperatorOutput as FencedPackageOperatorOutput,
)
from loushang.harness.cli.package_lifecycle import (
    accepts_fenced_package_cli_scope as accepts_fenced_package_cli_scope,
)
from loushang.harness.cli.package_lifecycle import (
    run_fenced_package_changes as run_fenced_package_changes,
)
from loushang.harness.cli.package_lifecycle import (
    run_fenced_package_removals as run_fenced_package_removals,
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

_ROUTES: FencedPackageCliRoutes[CodingPluginLifecycleStateLayout] = FencedPackageCliRoutes(
    product_id=CODING_PRODUCT_ID,
    admit_source=lambda layout, source: admit_coding_external_data_wheel(layout, source=source),
    open_application=lambda layout, workspace: _open_installed_product(layout, workspace=workspace),
    open_management=lambda layout: _ProductCliOwner(layout),
    removal_authority=lambda scope_id: _coding_cli_desired_authority(scope_id=scope_id),
    operation_prefix=_PACKAGE_OPERATION_PREFIX,
    runtime_prefix=_PACKAGE_RUNTIME_PREFIX,
    removal_namespace=_REMOVAL_ID_DOMAIN,
    removal_max_attempts=_REMOVAL_MAX_ATTEMPTS,
    program="loushang",
    repair_program="loushang-package-repair",
    gc_program="loushang-package-gc",
)
CODING_FENCED_CLI_ROUTES = _ROUTES
_package_operator_output = _ROUTES.output
_uninstall_operation_id = _ROUTES.removal_operation_id


def route_coding_fenced_data_wheels(
    layout: CodingPluginLifecycleStateLayout,
    *,
    action: Literal["install", "update"],
    workspace: Path,
    sources: Sequence[str],
    scope: str,
    stdout: TextIO,
    stderr: TextIO,
) -> int:
    return _ROUTES.change(
        layout, action=action, workspace=workspace, sources=sources,
        scope=scope, stdout=stdout, stderr=stderr,
    )


def uninstall_coding_fenced_data_wheels(
    layout: CodingPluginLifecycleStateLayout,
    *,
    workspace: Path,
    plugin_ids: Sequence[str],
    scope: str,
    stdout: TextIO,
    stderr: TextIO,
) -> int:
    return _ROUTES.remove(
        layout, workspace=workspace, plugin_ids=plugin_ids, scope=scope, stdout=stdout, stderr=stderr,
    )


__all__ = [
    "route_coding_fenced_data_wheels",
    "uninstall_coding_fenced_data_wheels",
]
