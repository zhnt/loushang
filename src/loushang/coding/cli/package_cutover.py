"""Explicit offline first-B cutover and reviewed old-workspace adoption."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from loushang.harness.cli.package_lifecycle import (
    PackageCutoverOperations,
    bind_coding_package_cutover_operations,
    run_coding_package_cutover_operator,
)

if TYPE_CHECKING:
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.package_product._coding_legacy_snapshot_member import (
        CodingPackagePreBCutover,
    )
    from loushang.harness.package_product._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
    )

_WINDOWS_CANDIDATE_ROUTE_ADMITTED = True


def _load_cutover_operations() -> PackageCutoverOperations[
    CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, SessionManager
]:
    from loushang.coding.control.settings_store import open_coding_workspace_settings
    from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP

    return bind_coding_package_cutover_operations(
        bootstrap=_FRESH_BOOTSTRAP,
        open_settings=open_coding_workspace_settings,
    )


def main(argv: Sequence[str] | None = None) -> int:
    return run_coding_package_cutover_operator(
        argv, admit_windows_candidate=_WINDOWS_CANDIDATE_ROUTE_ADMITTED,
        load_operations=_load_cutover_operations,
    )


if __name__ == "__main__":
    raise SystemExit(main())
