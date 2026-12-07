"""Explicit offline first-B cutover and reviewed old-workspace adoption."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial
from importlib.metadata import version
from typing import TYPE_CHECKING, Literal

from loushang.harness.cli.package_lifecycle import (
    PackageCutoverOperations,
    bind_coding_package_cutover_operations,
    run_package_cutover_operator,
)
from loushang.harness.package_product._coding_cutover_backup import (
    inspect_coding_package_cutover_backup,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)

if TYPE_CHECKING:
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.package_product._coding_legacy_snapshot_member import (
        CodingPackagePreBCutover,
    )

_WINDOWS_CANDIDATE_ROUTE_ADMITTED = True


_LegacyResourceKind = Literal["skill", "prompt", "theme"]
_LEGACY_DATA_ROUTES: tuple[tuple[_LegacyResourceKind, str], ...] = (
    ("skill", "Skill"),
    ("prompt", "Prompt"),
    ("theme", "Theme"),
)


def _load_cutover_operations() -> PackageCutoverOperations[
    CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, SessionManager
]:
    from loushang.coding.control.settings_store import open_coding_workspace_settings
    from loushang.coding.package.legacy_local_adoption import (
        _PRODUCT_REPLAY,
        adopt_coding_legacy_local_data_review,
    )
    from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP

    return bind_coding_package_cutover_operations(
        bootstrap=_FRESH_BOOTSTRAP,
        open_settings=open_coding_workspace_settings,
        replay=_PRODUCT_REPLAY,
        adopt_local=adopt_coding_legacy_local_data_review,
    )


def main(argv: Sequence[str] | None = None) -> int:
    return run_package_cutover_operator(
        argv, program="loushang-package-cutover", label="Coding",
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        runtime_version=partial(version, "loushang"),
        resource_kinds=_LEGACY_DATA_ROUTES,
        admit_windows_candidate=_WINDOWS_CANDIDATE_ROUTE_ADMITTED,
        windows_review_kinds=frozenset({"builtin"}),
        inspect_backup=inspect_coding_package_cutover_backup,
        load_operations=_load_cutover_operations,
    )


if __name__ == "__main__":
    raise SystemExit(main())
