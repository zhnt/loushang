"""Explicit offline first-B cutover and reviewed old-workspace adoption."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial
from importlib.metadata import version
from typing import TYPE_CHECKING, Literal

from loushang.harness.cli.package_lifecycle import (
    PackageCutoverOperations,
    PackageCutoverReviewRoute,
    run_package_cutover_operator,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)

if TYPE_CHECKING:
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.package_product._coding_cutover_backup import (
        CodingPackageCutoverBackupStatusV1,
    )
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


_REVIEW_HELP = {
    "disabled": (
        "read the first-B snapshot's scoped disabled-only migration review",
        "commit the offline first-B fence and return a disabled-only review",
        "accept exactly one reviewed snapshot and seed Product Desired State",
    ),
    "builtin": (
        "read a fenced old builtin Desired State review",
        "fence an eligible builtin-only old Desired State and return its review",
        "accept one reviewed old builtin Desired State into Product",
    ),
    "removed": (
        "read a fenced old local Plugin removal review",
        "fence an eligible old local removal set and return its review",
        "accept one reviewed old local removal set into Product",
    ),
}


def _load_cutover_operations() -> PackageCutoverOperations[
    CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, SessionManager
]:
    from loushang.coding.control.settings_store import open_coding_workspace_settings
    from loushang.coding.package.legacy_builtin_adoption import (
        adopt_coding_first_b_builtin_only,
    )
    from loushang.coding.package.legacy_local_adoption import (
        adopt_coding_legacy_local_data_review,
        replay_coding_posix_legacy_product_cutover,
    )
    from loushang.coding.package.legacy_removed_adoption import (
        adopt_coding_first_b_removed_local,
    )
    from loushang.coding.package.legacy_skill_cutover_admission import (
        _DATA_ADMISSION,
        admit_coding_single_legacy_skill_snapshot,
    )
    from loushang.coding.package.pre_b_snapshot import _FRESH_BOOTSTRAP
    from loushang.coding.package.product_runtime import (
        CODING_PACKAGE_PRODUCT_POLICY_REVISION,
        bootstrap_coding_accepted_disabled_only_product_plugins,
    )
    from loushang.harness.package_product._coding_legacy_builtin_review import (
        admit_coding_builtin_only_snapshot,
        review_coding_first_b_builtin_only,
    )
    from loushang.harness.package_product._coding_legacy_disabled_review import (
        review_coding_first_b_disabled_only,
    )
    from loushang.harness.package_product._coding_legacy_removed_review import (
        admit_coding_removed_local_snapshot,
        review_coding_first_b_removed_local,
    )
    from loushang.harness.package_product._coding_legacy_review import (
        review_coding_legacy_installed_local_source,
    )

    return PackageCutoverOperations(
        bootstrap=_FRESH_BOOTSTRAP,
        open_settings=open_coding_workspace_settings,
        review_routes={
            "disabled": PackageCutoverReviewRoute(
                read=review_coding_first_b_disabled_only,
                admit=None,
                adopt=bootstrap_coding_accepted_disabled_only_product_plugins,
            ),
            "builtin": PackageCutoverReviewRoute(
                read=review_coding_first_b_builtin_only,
                admit=admit_coding_builtin_only_snapshot,
                adopt=adopt_coding_first_b_builtin_only,
            ),
            "removed": PackageCutoverReviewRoute(
                read=review_coding_first_b_removed_local,
                admit=admit_coding_removed_local_snapshot,
                adopt=adopt_coding_first_b_removed_local,
            ),
        },
        read_local=partial(
            review_coding_legacy_installed_local_source,
            policy_revision=CODING_PACKAGE_PRODUCT_POLICY_REVISION,
        ),
        require_local=_DATA_ADMISSION.require_live_source,
        admit_local=admit_coding_single_legacy_skill_snapshot,
        adopt_local=adopt_coding_legacy_local_data_review,
        replay_posix=replay_coding_posix_legacy_product_cutover,
    )


def _inspect_backup(layout: CodingPluginLifecycleStateLayout) -> CodingPackageCutoverBackupStatusV1:
    from loushang.harness.package_product._coding_cutover_backup import (
        inspect_coding_package_cutover_backup,
    )

    return inspect_coding_package_cutover_backup(layout)


def main(argv: Sequence[str] | None = None) -> int:
    return run_package_cutover_operator(
        argv, program="loushang-package-cutover", label="Coding",
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        runtime_version=partial(version, "loushang"),
        review_help=_REVIEW_HELP,
        resource_kinds=_LEGACY_DATA_ROUTES,
        admit_windows_candidate=_WINDOWS_CANDIDATE_ROUTE_ADMITTED,
        windows_review_kinds=frozenset({"builtin"}),
        inspect_backup=_inspect_backup,
        load_operations=_load_cutover_operations,
    )


if __name__ == "__main__":
    raise SystemExit(main())
