"""Explicit offline first-B cutover and reviewed old-workspace adoption."""

from __future__ import annotations

import argparse
import os
from collections.abc import Callable, Sequence
from functools import partial
from importlib.metadata import version
from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast

from loushang.coding.control.settings_store import open_coding_workspace_settings
from loushang.coding.package.cutover_backup import inspect_coding_package_cutover_backup
from loushang.coding.package.epoch_layout import resolve_coding_package_epoch_layout
from loushang.coding.package.legacy_builtin_adoption import (
    adopt_coding_first_b_builtin_only,
)
from loushang.coding.package.legacy_builtin_review import (
    admit_coding_builtin_only_snapshot,
    review_coding_first_b_builtin_only,
)
from loushang.coding.package.legacy_disabled_review import (
    review_coding_first_b_disabled_only,
)
from loushang.coding.package.legacy_local_adoption import (
    adopt_coding_legacy_local_data_review,
    replay_coding_posix_legacy_product_cutover,
)
from loushang.coding.package.legacy_removed_adoption import (
    adopt_coding_first_b_removed_local,
)
from loushang.coding.package.legacy_removed_review import (
    admit_coding_removed_local_snapshot,
    review_coding_first_b_removed_local,
)
from loushang.coding.package.legacy_review import (
    review_coding_legacy_installed_local_source,
)
from loushang.coding.package.legacy_skill_cutover_admission import (
    admit_coding_single_legacy_skill_snapshot,
    require_coding_fenced_single_legacy_data,
)
from loushang.coding.package.legacy_snapshot_member import CodingFencedEpochRuntime
from loushang.coding.package.pre_b_snapshot import _FRESH_BOOTSTRAP
from loushang.coding.package.product_runtime import (
    CODING_PACKAGE_PRODUCT_POLICY_REVISION,
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    bootstrap_coding_accepted_disabled_only_product_plugins,
)
from loushang.coding.plugin_manager.lifecycle import (
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.cli.package_lifecycle import (
    run_package_operator_command,
    write_package_operator_result,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)

if TYPE_CHECKING:
    from loushang.harness.package_product._legacy_local_migration import (
        _FirstAcceptanceRecord,
        _FirstAcceptanceReview,
    )
    from loushang.harness.package_product._plugin_bootstrap import _CutoverReview

_WINDOWS_CANDIDATE_ROUTE_ADMITTED = True


_LegacyResourceKind = Literal["skill", "prompt", "theme"]
_LEGACY_DATA_ROUTES: tuple[tuple[_LegacyResourceKind, str], ...] = (
    ("skill", "Skill"),
    ("prompt", "Prompt"),
    ("theme", "Theme"),
)


class _SelectCutoverAction(argparse.Action):
    def __call__(
        self, parser: argparse.ArgumentParser, namespace: argparse.Namespace,
        values: str | Sequence[str] | None, option_string: str | None = None,
    ) -> None:
        action, kind = self.const
        setattr(namespace, self.dest, (action, kind, values))


def main(argv: Sequence[str] | None = None) -> int:
    review_routes = {
        "disabled": (
            (
                "read the first-B snapshot's scoped disabled-only migration review",
                "commit the offline first-B fence and return a disabled-only review",
                "accept exactly one reviewed snapshot and seed Product Desired State",
            ),
            review_coding_first_b_disabled_only,
            None,
            bootstrap_coding_accepted_disabled_only_product_plugins,
        ),
        "builtin": (
            (
                "read a fenced old builtin Desired State review",
                "fence an eligible builtin-only old Desired State and return its review",
                "accept one reviewed old builtin Desired State into Product",
            ),
            review_coding_first_b_builtin_only,
            admit_coding_builtin_only_snapshot,
            adopt_coding_first_b_builtin_only,
        ),
        "removed": (
            (
                "read a fenced old local Plugin removal review",
                "fence an eligible old local removal set and return its review",
                "accept one reviewed old local removal set into Product",
            ),
            review_coding_first_b_removed_local,
            admit_coding_removed_local_snapshot,
            adopt_coding_first_b_removed_local,
        ),
    }
    parser = argparse.ArgumentParser(prog="loushang-package-cutover")
    parser.add_argument("--workspace", default=".", help="existing Coding workspace")
    parser.add_argument(
        "--windows-candidate",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    actions = parser.add_mutually_exclusive_group()
    add_action = partial(actions.add_argument, dest="cutover_action", action=_SelectCutoverAction)
    add_action(
        "--backup-status",
        nargs=0,
        const=("backup", None),
        help="read the current cutover snapshot owner's verified status",
    )
    for kind, ((read_help, _, _), *_handlers) in review_routes.items():
        add_action(
            f"--review-legacy-{kind}-only", nargs=0, const=("review", kind), help=read_help,
        )
    add_action(
        "--review-legacy-local-plugin",
        const=("review_local", None),
        metavar="PLUGIN_ID",
        help="read one installed local Plugin review under an existing first-B fence",
    )
    for kind, ((_, prepare_help, _), *_handlers) in review_routes.items():
        add_action(
            f"--prepare-legacy-{kind}-review", nargs=0, const=("prepare", kind), help=prepare_help,
        )
    for kind, label in _LEGACY_DATA_ROUTES:
        add_action(
            f"--prepare-legacy-local-{kind}-review",
            const=("prepare_local", kind),
            metavar="PLUGIN_ID",
            help=f"fence eligible old local {label}s and review one Plugin",
        )
    for kind, ((_, _, adopt_help), *_handlers) in review_routes.items():
        add_action(
            f"--adopt-legacy-{kind}-review", const=("adopt", kind), metavar="REVIEW_ID", help=adopt_help,
        )
    for kind, label in _LEGACY_DATA_ROUTES:
        add_action(
            f"--adopt-legacy-local-{kind}-review",
            nargs=2,
            const=("adopt_local", kind),
            metavar=("PLUGIN_ID", "REVIEW_ID"),
            help=f"accept a reviewed old local {label} and complete its Product adoption",
        )
    args = parser.parse_args(argv)
    action, selected_kind, value = cast(
        "tuple[str, str | None, str | list[str] | None]",
        args.cutover_action or ("fresh", None, None),
    )

    def execute(workspace: Path) -> dict[str, object] | int:
        lifecycle = resolve_coding_plugin_lifecycle_state_layout(workspace)
        epoch = resolve_coding_package_epoch_layout(lifecycle)
        if action == "backup":
            document = inspect_coding_package_cutover_backup(lifecycle).to_dict()
            return write_package_operator_result(document)
        windows = os.name == "nt"
        if windows:
            if (
                not args.windows_candidate
                or not _WINDOWS_CANDIDATE_ROUTE_ADMITTED
                or (action != "fresh" and selected_kind != "builtin")
            ):
                raise RuntimeError(
                    "Windows Coding Product write CLI requires an admitted candidate"
                )
        elif args.windows_candidate:
            raise ValueError("Windows Product candidate requires Windows")
        read_review: Callable[[CodingFencedEpochRuntime], _CutoverReview] | None = None
        first_settings = None
        snapshot_admission: Callable[..., None] | None = None
        disabled_only = False
        if action in {"review", "prepare"}:
            _, project_review, admit_snapshot, _ = review_routes[cast(str, selected_kind)]
            settings = open_coding_workspace_settings(workspace)
            # Only the cross-platform builtin review can reach this branch on Windows.
            def read_settings_review(owner: CodingFencedEpochRuntime) -> _CutoverReview:
                return project_review(
                    lifecycle, cast(PackageProductPosixFencedRuntimeOwner, owner),
                    settings_manager=settings,
                )

            read_review = read_settings_review
            disabled_only = admit_snapshot is None
            if action == "prepare":
                first_settings = settings
                if admit_snapshot is not None:
                    snapshot_admission = partial(admit_snapshot, lifecycle)
        elif action in {"review_local", "prepare_local"} and value:
            review_plugin_id = cast(str, value)
            prepare_kind = cast("_LegacyResourceKind | None", selected_kind)

            def read_local(owner: CodingFencedEpochRuntime) -> _FirstAcceptanceReview:
                posix_owner = cast(PackageProductPosixFencedRuntimeOwner, owner)
                if prepare_kind is not None:
                    require_coding_fenced_single_legacy_data(
                        lifecycle, posix_owner, plugin_id=review_plugin_id, resource_kind=prepare_kind
                    )
                return review_coding_legacy_installed_local_source(
                    lifecycle,
                    posix_owner,
                    plugin_id=review_plugin_id,
                    policy_revision=CODING_PACKAGE_PRODUCT_POLICY_REVISION,
                )
            read_review = read_local
            if prepare_kind is not None:
                first_settings = open_coding_workspace_settings(workspace)
                snapshot_admission = partial(
                    admit_coding_single_legacy_skill_snapshot, lifecycle,
                    plugin_id=review_plugin_id, resource_kind=prepare_kind,
                )

        if read_review is not None:
            document = _FRESH_BOOTSTRAP.review_cutover(
                lifecycle, epoch, windows=windows, read_review=read_review,
                first_settings=first_settings, runtime_version=partial(version, "loushang"),
                snapshot_admission=snapshot_admission, disabled_only=disabled_only,
            )
            return write_package_operator_result(document)

        if action == "adopt" and (windows or value):
            # The Windows gate admits only builtin adoption.
            adopt_review = (
                partial(adopt_coding_first_b_builtin_only, windows_candidate=True)
                if windows else cast(
                    "Callable[..., _FirstAcceptanceRecord[_FirstAcceptanceReview]]",
                    review_routes[cast(str, selected_kind)][3],
                )
            )
            receipt = adopt_review(
                lifecycle,
                open_coding_workspace_settings(workspace),
                workspace=workspace,
                accepted_review_id=cast(str, value),
                runtime_version=version("loushang"),
                runtime_protocol_epoch=CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
            )
            return write_package_operator_result(
                {
                    "disposition": "adopted",
                    "acceptanceId": receipt.acceptance_id,
                    "reviewId": receipt.review.review_id,
                },
            )
        if action == "adopt_local":
            plugin_id, review_id = cast("list[str]", value)
            adopted = adopt_coding_legacy_local_data_review(
                lifecycle,
                workspace=workspace,
                plugin_id=plugin_id,
                accepted_review_id=review_id,
                runtime_version=version("loushang"),
                runtime_protocol_epoch=CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
                resource_kind=cast(_LegacyResourceKind, selected_kind),
            )
            return write_package_operator_result(
                {
                    "disposition": "adopted",
                    "pluginId": plugin_id,
                    "reviewId": review_id,
                    "acceptanceId": adopted.acceptance.acceptance_id,
                    "installOperationId": adopted.installation.operation_id,
                    "enableOperationId": (
                        None
                        if adopted.enablement is None
                        else adopted.enablement.enable_operation_id
                    ),
                },
            )
        namespace_id = _FRESH_BOOTSTRAP.operator(
            lifecycle, epoch, workspace=workspace, windows=windows,
            runtime_version=partial(version, "loushang"),
            open_settings=open_coding_workspace_settings,
            replay_posix=replay_coding_posix_legacy_product_cutover,
        )
        return {
            "disposition": "fenced",
            "namespaceId": namespace_id,
            "storeId": epoch.store_id,
        }

    return run_package_operator_command(
        args.workspace,
        execute,
        not_directory="Coding workspace must be a directory",
        refused="Coding Package Product cutover refused",
    )


if __name__ == "__main__":
    raise SystemExit(main())
