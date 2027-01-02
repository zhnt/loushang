"""Shared Package lifecycle and standalone operator command execution."""

from __future__ import annotations

import inspect
import json
import os
import secrets
import sys
from argparse import SUPPRESS, Action, ArgumentParser, Namespace
from collections.abc import Callable, Mapping, Sequence
from contextlib import closing
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from importlib.metadata import PackageNotFoundError
from operator import attrgetter
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    Literal,
    NamedTuple,
    Protocol,
    TextIO,
    TypeVar,
    cast,
)
from uuid import uuid4

from loushang.foundation.json import _unique_json_object_hook
from loushang.harness.host.types import HostActionResult
from loushang.harness.package_product._coding_private_installation import (
    _ARCH_PLUGIN_ID,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataRestorePlanV1,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.resources.packages.product_contract import (
    PACKAGE_REPAIR_ACTIONS_V1,
    PACKAGE_REPAIR_INSPECTIONS_V1,
    PackageProductLifecycleAction,
    PackageProductLifecycleRecordV1,
    PackageRepairActionV1,
    PackageRepairResultPort,
    canonicalize_package_product_scope,
    is_package_operator_code,
    package_operator_error_code,
)
from loushang.harness.workspace.paths import require_workspace_directory

if TYPE_CHECKING:
    from loushang.harness.cli.agent_args import AgentCliArgs
    from loushang.harness.cli.plugin_management import WorkspacePluginManagementCli
    from loushang.harness.package_product._application_runtime import (
        FencedOrdinaryProductApplication,
        FencedProductManagementApplication,
        PackageChangeFailureEvidence,
        PackageRemovalFailureEvidence,
        _ProductSessionIdentity,
    )
    from loushang.harness.package_product._coding_legacy_snapshot_member import (
        CodingPackagePreBCutover,
    )
    from loushang.harness.package_product._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
    )
    from loushang.harness.package_product._legacy_local_migration import (
        _FirstAcceptanceRecord,
    )
    from loushang.harness.package_product._legacy_runtime import (
        _FencedRuntime,
    )
    from loushang.harness.package_product._plugin_bootstrap import (
        FreshProductBootstrap,
        _CutoverReview,
        _FreshCutover,
        _FreshWorkspaceLayout,
    )
    from loushang.harness.plugin_management._private_data_expiry import ExpiryPlan
    from loushang.harness.plugin_management._private_data_records import (
        PrivateDataRestorePlanWire,
    )
    from loushang.harness.plugin_management.application import (
        PluginManagementInstallationViewV1,
    )
    from loushang.harness.plugin_management.desired_command import (
        PluginDesiredCommandAuthorityV1,
    )
    from loushang.harness.plugin_management.records import PluginInstallationKeyV1

_RecordT = TypeVar("_RecordT")
_CutoverLayoutT = TypeVar("_CutoverLayoutT", bound="_FreshWorkspaceLayout")
_CutoverSnapshotT = TypeVar("_CutoverSnapshotT", bound="_FreshCutover")
_CutoverSessionT = TypeVar("_CutoverSessionT", bound="_ProductSessionIdentity")


class PackageCutoverReviewRoute(NamedTuple):
    read: Callable[..., _CutoverReview]
    admit: Callable[..., None] | None
    adopt: Callable[..., _FirstAcceptanceRecord[Any]]


class _LocalAdoptionInstall(Protocol):
    @property
    def operation_id(self) -> str: ...


class _LocalAdoptionEnablement(Protocol):
    @property
    def enable_operation_id(self) -> str: ...


class _LocalAdoptionReceipt(Protocol):
    @property
    def acceptance(self) -> _FirstAcceptanceRecord[Any]: ...

    @property
    def installation(self) -> _LocalAdoptionInstall: ...

    @property
    def enablement(self) -> _LocalAdoptionEnablement | None: ...


@dataclass(frozen=True, slots=True)
class PackageCutoverOperations(Generic[_CutoverLayoutT, _CutoverSnapshotT, _CutoverSessionT]):
    """Open only after the operator has selected a cutover or adoption route."""

    bootstrap: FreshProductBootstrap[_CutoverLayoutT, _CutoverSnapshotT, _CutoverSessionT]
    review_routes: Mapping[str, PackageCutoverReviewRoute]
    read_local: Callable[..., _CutoverReview]
    require_local: Callable[..., None]
    admit_local: Callable[..., None]
    adopt_local: Callable[..., _LocalAdoptionReceipt]
    replay_posix: Callable[..., None]


def bind_coding_package_cutover_operations(
    *,
    bootstrap: FreshProductBootstrap[
        CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, _CutoverSessionT,
    ],
) -> PackageCutoverOperations[
    CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, _CutoverSessionT,
]:
    """Use the same accepted routes for explicit commands and interrupted replay."""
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
    from loushang.harness.package_product._coding_legacy_source_consumption import (
        bind_coding_legacy_product_replay,
    )
    from loushang.harness.package_product._coding_legacy_source_evidence import (
        _DATA_ADMISSION,
        admit_coding_single_legacy_skill_snapshot,
    )

    replay = bind_coding_legacy_product_replay(bootstrap=bootstrap)
    return PackageCutoverOperations(
        bootstrap=bootstrap,
        review_routes={
            "disabled": PackageCutoverReviewRoute(review_coding_first_b_disabled_only, None, replay.disabled[1]),
            "builtin": PackageCutoverReviewRoute(
                review_coding_first_b_builtin_only, admit_coding_builtin_only_snapshot, replay.builtin[1],
            ),
            "removed": PackageCutoverReviewRoute(
                review_coding_first_b_removed_local, admit_coding_removed_local_snapshot, replay.removed[1],
            ),
        },
        read_local=partial(
            review_coding_legacy_installed_local_source, policy_revision=bootstrap.source_catalogs.policy_revision,
        ),
        require_local=_DATA_ADMISSION.require_live_source,
        admit_local=admit_coding_single_legacy_skill_snapshot,
        adopt_local=replay.adopt_local,
        replay_posix=replay.replay,
    )


_CUTOVER_REVIEW_HELP = {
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


class _SelectCutoverAction(Action):
    def __call__(
        self, parser: ArgumentParser, namespace: Namespace,
        values: str | Sequence[str] | None, option_string: str | None = None,
    ) -> None:
        action, kind = self.const
        setattr(namespace, self.dest, (action, kind, values))


def run_coding_package_cutover_operator(
    argv: Sequence[str] | None, *,
    admit_windows_candidate: bool,
    load_bootstrap: Callable[[], FreshProductBootstrap[
        CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, _CutoverSessionT,
    ]],
) -> int:
    """Keep read-only backup status independent of Product startup."""
    from loushang.harness.package_product._coding_cutover_backup import (
        inspect_coding_package_cutover_backup,
    )
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.resources.packages.product_local_wheel_policy import (
        LEGACY_DATA_TRUST_CLASS_BY_RESOURCE_KIND,
    )

    label = "Coding"
    resource_kinds = tuple(
        (kind, kind.title()) for kind in LEGACY_DATA_TRUST_CLASS_BY_RESOURCE_KIND
    )
    parser = ArgumentParser(prog="loushang-package-cutover")
    parser.add_argument("--workspace", default=".", help=f"existing {label} workspace")
    parser.add_argument("--windows-candidate", action="store_true", help=SUPPRESS)
    actions = parser.add_mutually_exclusive_group()
    add_action = partial(
        actions.add_argument, dest="cutover_action", action=_SelectCutoverAction
    )
    add_action(
        "--backup-status", nargs=0, const=("backup", None),
        help="read the current cutover snapshot owner's verified status",
    )
    for kind, help_text in _CUTOVER_REVIEW_HELP.items():
        add_action(
            f"--review-legacy-{kind}-only", nargs=0,
            const=("review", kind), help=help_text[0],
        )
    add_action(
        "--review-legacy-local-plugin", const=("review_local", None),
        metavar="PLUGIN_ID",
        help="read one installed local Plugin review under an existing first-B fence",
    )
    for kind, help_text in _CUTOVER_REVIEW_HELP.items():
        add_action(
            f"--prepare-legacy-{kind}-review", nargs=0,
            const=("prepare", kind), help=help_text[1],
        )
    for kind, title in resource_kinds:
        add_action(
            f"--prepare-legacy-local-{kind}-review", const=("prepare_local", kind),
            metavar="PLUGIN_ID", help=f"fence eligible old local {title}s and review one Plugin",
        )
    for kind, help_text in _CUTOVER_REVIEW_HELP.items():
        add_action(
            f"--adopt-legacy-{kind}-review", const=("adopt", kind),
            metavar="REVIEW_ID", help=help_text[2],
        )
    for kind, title in resource_kinds:
        add_action(
            f"--adopt-legacy-local-{kind}-review", nargs=2, const=("adopt_local", kind),
            metavar=("PLUGIN_ID", "REVIEW_ID"),
            help=f"accept a reviewed old local {title} and complete its Product adoption",
        )
    args = parser.parse_args(argv)
    action, selected_kind, value = cast(
        "tuple[str, str | None, str | list[str] | None]",
        args.cutover_action or ("fresh", None, None),
    )

    def execute(workspace: Path) -> dict[str, object] | int:
        if action == "backup":
            return write_package_operator_result(inspect_coding_package_cutover_backup(
                resolve_coding_plugin_lifecycle_state_layout(workspace),
            ).to_dict())
        ops = bind_coding_package_cutover_operations(bootstrap=load_bootstrap())
        bootstrap = ops.bootstrap
        layout = bootstrap.resolve_layout(workspace)
        epoch = bootstrap.cutover.resolve_epoch(layout)
        windows = os.name == "nt"
        if windows:
            if (
                not args.windows_candidate
                or not admit_windows_candidate
                or (action != "fresh" and selected_kind != "builtin")
            ):
                raise RuntimeError(
                    f"Windows {label} Product write CLI requires an admitted candidate"
                )
        elif args.windows_candidate:
            raise ValueError("Windows Product candidate requires Windows")
        if action in {"review", "prepare"}:
            route = ops.review_routes[cast(str, selected_kind)]
            settings = bootstrap.open_settings(workspace)
            return write_package_operator_result(bootstrap.review_cutover(
                layout, epoch, windows=windows,
                read_review=partial(
                    route.read, layout, settings_manager=settings,
                ),
                first_settings=settings if action == "prepare" else None,
                snapshot_admission=(
                    partial(route.admit, layout)
                    if action == "prepare" and route.admit is not None else None
                ),
                disabled_only=route.admit is None,
            ))
        if action in {"review_local", "prepare_local"} and value:
            plugin_id = cast(str, value)
            prepare_kind = selected_kind

            def read_local_review(owner: _FencedRuntime) -> _CutoverReview:
                if prepare_kind is not None:
                    ops.require_local(layout, owner, plugin_id=plugin_id, resource_kind=prepare_kind)
                return ops.read_local(layout, owner, plugin_id=plugin_id)

            return write_package_operator_result(bootstrap.review_cutover(
                layout, epoch, windows=windows, read_review=read_local_review,
                first_settings=bootstrap.open_settings(workspace) if prepare_kind is not None else None,
                snapshot_admission=(
                    partial(ops.admit_local, layout, plugin_id=plugin_id, resource_kind=prepare_kind)
                    if prepare_kind is not None else None
                ),
            ))
        if action == "adopt" and (windows or value):
            adopt = ops.review_routes[cast(str, selected_kind)].adopt
            if windows:
                adopt = partial(adopt, windows_candidate=True)
            receipt = adopt(
                layout, bootstrap.open_settings(workspace), workspace=workspace,
                accepted_review_id=cast(str, value), runtime_version=bootstrap.read_installed_version(),
                runtime_protocol_epoch=bootstrap.runtime_protocol_epoch,
            )
            return write_package_operator_result({
                "disposition": "adopted",
                "acceptanceId": receipt.acceptance_id,
                "reviewId": receipt.review.review_id,
            })
        if action == "adopt_local":
            local_id, review_id = cast("list[str]", value)
            local_receipt = ops.adopt_local(
                layout, workspace=workspace, plugin_id=local_id,
                accepted_review_id=review_id, resource_kind=selected_kind,
                runtime_version=bootstrap.read_installed_version(),
                runtime_protocol_epoch=bootstrap.runtime_protocol_epoch,
            )
            acceptance_id = local_receipt.acceptance.acceptance_id
            installation_id = local_receipt.installation.operation_id
            enablement = local_receipt.enablement
            return write_package_operator_result({
                "disposition": "adopted",
                "pluginId": local_id,
                "reviewId": review_id,
                "acceptanceId": acceptance_id,
                "installOperationId": installation_id,
                "enableOperationId": None if enablement is None else enablement.enable_operation_id,
            })
        namespace_id = bootstrap.operator(
            layout, epoch, workspace=workspace, windows=windows,
            replay_posix=ops.replay_posix,
        )
        return {"disposition": "fenced", "namespaceId": namespace_id, "storeId": epoch.store_id}

    return run_package_operator_command(
        args.workspace, execute, not_directory=f"{label} workspace must be a directory",
        refused=f"{label} Package Product cutover refused",
    )

PRIVATE_DATA_ACCESS_ACTIONS = frozenset({
    "preview", "backup", "backup-status", "backup-verify",
    "restore-preview", "backup-expiry-preview",
})


def add_private_data_operator_commands(
    parser: ArgumentParser, *, installation_name: str
) -> None:
    commands = parser.add_subparsers(dest="action", required=True)
    for action, help_text, required in (
        ("preview", "read exact Installation deletion target", ()),
        ("backup", "retain a verified Installation backup", ()),
        ("backup-status", "read verified backup retention", ()),
        ("backup-verify", "verify one exact backup", ("--backup-id",)),
        ("backup-expiry-preview", "read an exact, confirmed restore-backed backup expiry plan",
         ("--backup-id", "--confirmation-id")),
        ("backup-expiry-confirm", "confirm one exact backup expiry plan",
         ("--plan-file", "--accept-fingerprint")),
        ("backup-expire", f"expire only a separately confirmed {installation_name} backup",
         ("--plan-file", "--confirmation-file")),
        ("restore-preview", "read one exact, offline backup restore plan", ("--backup-id",)),
        ("restore", "restore only a previewed, accepted backup into absent data",
         ("--plan-file", "--accept-fingerprint")),
        ("restore-confirm", f"confirm one completed and verified {installation_name} restore",
         ("--backup-id",)),
        ("restore-confirm-verify", "reopen one exact restore confirmation",
         ("--backup-id", "--confirmation-id")),
        ("confirm", "separately confirm one unchanged preview fingerprint",
         ("--plan-file", "--accept-fingerprint")),
        ("delete", "delete only the separately confirmed, removed Installation",
         ("--plan-file", "--confirmation-file")),
    ):
        command = commands.add_parser(action, help=help_text)
        for option in required:
            command.add_argument(option, required=True)
        if action in {"restore-confirm", "restore-confirm-verify"}:
            command.add_argument("--plan-file")


class _PrivateDataRecord(Protocol):
    def to_dict(self) -> dict[str, object]: ...


class _PrivateDataPlan(_PrivateDataRecord, Protocol):
    @property
    def fingerprint(self) -> str: ...


_PrivateDataPlanT = TypeVar("_PrivateDataPlanT", bound=_PrivateDataPlan)
_RestorePlanContra = TypeVar("_RestorePlanContra", bound=_PrivateDataPlan, contravariant=True)
_ExpiryPlanContra = TypeVar("_ExpiryPlanContra", bound=_PrivateDataPlan, contravariant=True)
_ExpiryConfirmationContra = TypeVar("_ExpiryConfirmationContra", contravariant=True)


class _PrivateDataRestoreOutcome(Protocol):
    @property
    def backup_id(self) -> str: ...

    @property
    def disposition(self) -> str: ...

    @property
    def restore_id(self) -> str: ...


_RestoreWireT = TypeVar("_RestoreWireT", bound="PrivateDataRestorePlanWire")
_ExpiryWireT = TypeVar("_ExpiryWireT", bound="ExpiryPlan")


class _PrivateDataAccess(Protocol):
    def status(self) -> _PrivateDataRecord: ...
    def retain(self) -> _PrivateDataRecord: ...
    def verify(self, backup_id: str, /) -> _PrivateDataRecord: ...
    def deletion_preview(self) -> _PrivateDataPlan: ...
    def restore_preview(self, backup_id: str, /) -> _PrivateDataPlan: ...
    def backup_expiry_preview(self, backup_id: str, confirmation_id: str, /) -> _PrivateDataPlan: ...


class _PosixPrivateDataAccess(_PrivateDataAccess, Protocol):
    def confirm_restore(self, backup_id: str, /) -> _PrivateDataRecord: ...
    def verify_restore_confirmation(
        self, backup_id: str, confirmation_id: str, /
    ) -> _PrivateDataRecord: ...



class _WindowsPrivateDataCommands(
    _PrivateDataAccess,
    Protocol[_RestorePlanContra, _ExpiryPlanContra, _ExpiryConfirmationContra],
):
    def restore(self, plan: _RestorePlanContra, /) -> _PrivateDataRestoreOutcome: ...
    def restore_confirm(self, plan: _RestorePlanContra, /) -> _PrivateDataRecord: ...
    def restore_confirm_verify(
        self, plan: _RestorePlanContra, confirmation_id: str, /
    ) -> _PrivateDataRecord: ...
    def backup_expiry_confirm(
        self, plan: _ExpiryPlanContra, /, *, actor_id: str, policy_revision: str
    ) -> _PrivateDataRecord: ...
    def backup_expire(
        self, plan: _ExpiryPlanContra, confirmation: _ExpiryConfirmationContra, /
    ) -> _PrivateDataRecord: ...
    def deletion_preview(self) -> PluginPrivateDataDeletionPlanV1: ...
    def deletion_confirm(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        /,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> object: ...
    def delete_confirmed(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        /,
    ) -> _PrivateDataRecord: ...


def _private_data_operator_platform(
    os_name: str, system_platform: str,
) -> Literal["posix", "windows"] | None:
    """Select an admitted private-data operator route for the native platform."""
    if os_name == "nt":
        return "windows"
    if os_name == "posix" and system_platform.startswith("linux"):
        return "posix"
    return None


class _OpenWindowsPrivateData(Protocol):
    def __call__(
        self, workspace: Path, *, layout: CodingPluginLifecycleStateLayout, runtime_version: str,
    ) -> _WindowsPrivateDataCommands[
        CodingArchPrivateDataRestorePlanV1, CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
    ]: ...


def run_coding_arch_private_data_operator(
    argv: Sequence[str] | None,
    *,
    load_clients: Callable[[], tuple[
        Callable[[Path], _PosixPrivateDataAccess],
        _OpenWindowsPrivateData,
        FreshProductBootstrap[CodingPluginLifecycleStateLayout, Any, Any],
    ]],
) -> int:
    """Run both native operator routes through the installed Package clients."""
    product_label = "Coding"
    label = f"{product_label} private-data"
    records = _CODING_ARCH_PRIVATE_DATA_RECORDS
    parser = ArgumentParser(prog="loushang-plugin-private-data")
    parser.add_argument("--workspace", default=".", help=f"fenced {product_label} workspace")
    parser.add_argument("--plugin-id", required=True, help=f"currently only {_ARCH_PLUGIN_ID}")
    add_private_data_operator_commands(parser, installation_name="Arch")
    args = parser.parse_args(argv)

    selected = _private_data_operator_platform(os.name, sys.platform)
    if selected is None:
        sys.stderr.write(f"{label} command refused: platform_unsupported\n")
        return 1
    if args.plugin_id != _ARCH_PLUGIN_ID:
        sys.stderr.write(f"{label} command refused: plugin_type_unopened\n")
        return 1

    def execute(workspace: Path) -> dict[str, object]:
        open_posix, open_windows, product_bootstrap = load_clients()
        if selected == "windows":
            windows = open_windows(
                workspace, layout=product_bootstrap.resolve_layout(workspace),
                runtime_version=product_bootstrap.read_installed_version(),
            )
            if args.action in PRIVATE_DATA_ACCESS_ACTIONS:
                return run_private_data_access(windows, args)
            return run_windows_private_data_action(
                windows, args, records=records,
                actor_id="local-operator:windows-private-data-cli", label=label,
            )
        if args.action in PRIVATE_DATA_ACCESS_ACTIONS:
            return run_private_data_access(open_posix(workspace), args)
        if args.action in {"restore-confirm", "restore-confirm-verify"}:
            posix = open_posix(workspace)
            return run_private_data_restore_confirmation(
                args, target=args.backup_id, confirm=posix.confirm_restore,
                verify=posix.verify_restore_confirmation,
            )
        return run_posix_arch_private_data_action(
            workspace, product_bootstrap.resolve_layout(workspace), args,
            product_label=product_label, product_bootstrap=product_bootstrap, records=records,
        )

    return run_package_operator_command(
        args.workspace,
        execute,
        not_directory=f"{product_label} workspace is not a directory",
        refused=f"{label} command refused",
        failure_reason="operation_refused",
    )


def run_posix_arch_private_data_action(
    workspace: Path,
    layout: CodingPluginLifecycleStateLayout,
    args: Namespace,
    *,
    product_label: str,
    product_bootstrap: FreshProductBootstrap[CodingPluginLifecycleStateLayout, Any, Any],
    records: PrivateDataOperatorProfile[
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
    ],
) -> dict[str, object]:
    """Use the POSIX SDK's Installation, restore and expiry owners for CLI writes."""
    from loushang.harness.package_product._coding_posix_private_deletion import (
        CodingArchPrivateDataDeletionOwner,
    )
    from loushang.harness.package_product._coding_posix_private_deletion_journal import (
        CodingArchPrivateDataDeletionJournal,
    )
    from loushang.harness.package_product._coding_posix_private_sdk import (
        CodingArchPrivateDataBackupClientV1,
    )
    from loushang.harness.package_product._private_data_custody import (
        hold_posix_private_data_product,
    )
    from loushang.harness.plugin_management.private_data_deletion import (
        PluginPrivateDataDeletionCoordinator,
    )
    from loushang.harness.plugin_management.private_data_deletion_journal import (
        bind_private_data_journals,
    )

    sdk = CodingArchPrivateDataBackupClientV1
    label = f"{product_label} private-data"
    with hold_posix_private_data_product(
        product_bootstrap.open_installed_application(layout, workspace=workspace),
        error=f"{label} Product owner is unsupported",
    ) as product:
        if args.action == "restore":
            key = sdk._installation_key_for_scope(layout.scope_id)
            owner = sdk._restore_owner(layout, product)
            plan = records.read_restore(args.plan_file, installation=key)
            return run_private_data_restore(
                args, plan,
                restore=lambda accepted: owner._restore(
                    key, accepted.backup_id, expected_plan=accepted, operator_submission=True,
                ),
                refused=records.restore_refused,
            )
        if args.action in {"backup-expiry-confirm", "backup-expire"}:
            key = sdk._installation_key_for_scope(layout.scope_id)
            expiry_plan = records.read_expiry(args.plan_file, installation=key)
            expiry = sdk._expiry_owner(layout, product)
            return run_private_data_expiry(
                args, expiry_plan, confirm=expiry.confirm, expire=expiry.expire,
                read_confirmation=records.read_expiry_confirmation, actor_id=sdk._expiry_actor,
                policy_revision=records.expiry_policy_revision, refused=records.expiry_refused,
            )

        product.assert_root_gc_authority_current()
        confirmations, deletion = bind_private_data_journals(
            product.state_root, CodingArchPrivateDataDeletionJournal,
        )
        coordinator = PluginPrivateDataDeletionCoordinator(
            CodingArchPrivateDataDeletionOwner(layout, product, confirmations, deletion),
            confirmation_authority=confirmations,
        )
        key = sdk._installation_key_for_scope(layout.scope_id)
        return run_private_data_deletion(
            args, records,
            preview=lambda: coordinator.preview(key),
            record=lambda plan, confirmation: confirmations.record_confirmation(
                plan, confirmation, actor_id=sdk._expiry_actor(), policy_revision=records.deletion_policy_revision,
            ),
            delete=coordinator.delete,
            confirmation_prefix=records.deletion_confirmation_prefix,
            label=label,
            preview_first=True,
            installation_key=key,
        )


def run_windows_private_data_action(
    client: _WindowsPrivateDataCommands[_RestoreWireT, _ExpiryWireT, _RecordT],
    args: Namespace,
    *,
    records: PrivateDataOperatorProfile[_RestoreWireT, _ExpiryWireT, _RecordT],
    actor_id: str,
    label: str,
) -> dict[str, object]:
    """Select the operation after the native client has been admitted."""
    action = args.action
    if action in {"restore-confirm", "restore-confirm-verify"}:
        return run_private_data_restore_confirmation(
            args, target=records.read_windows_restore_confirmation_target(args),
            confirm=client.restore_confirm, verify=client.restore_confirm_verify,
        )
    if action == "restore":
        return run_private_data_restore(
            args, records.read_restore(args.plan_file),
            restore=client.restore, refused=records.restore_refused,
        )
    if action in {"backup-expiry-confirm", "backup-expire"}:
        return run_private_data_expiry(
            args, records.read_expiry(args.plan_file),
            confirm=client.backup_expiry_confirm, expire=client.backup_expire,
            read_confirmation=records.read_expiry_confirmation,
            actor_id=lambda: actor_id, policy_revision=records.expiry_policy_revision,
            refused=records.expiry_refused,
        )
    if action in {"confirm", "delete"}:
        return run_private_data_deletion(
            args, records,
            preview=client.deletion_preview,
            record=lambda plan, confirmation: client.deletion_confirm(
                plan, confirmation, actor_id=actor_id,
                policy_revision=records.deletion_policy_revision,
            ),
            delete=client.delete_confirmed,
            confirmation_prefix=records.deletion_confirmation_prefix,
            label=label,
            preview_first=False,
        )
    raise ValueError(f"{label} command action is invalid")


def run_private_data_access(
    client: _PrivateDataAccess, args: Namespace
) -> dict[str, object]:
    """Use the supplied Product client and the existing operator record shapes."""
    action = args.action
    if action == "preview":
        field, plan = "plan", client.deletion_preview()
    elif action == "backup-status":
        return {"backupRetention": client.status().to_dict()}
    elif action == "backup":
        return {"backupReceipt": client.retain().to_dict()}
    elif action == "backup-verify":
        return {"backupReceipt": client.verify(args.backup_id).to_dict()}
    elif action == "restore-preview":
        field, plan = "restorePlan", client.restore_preview(args.backup_id)
    elif action == "backup-expiry-preview":
        plan = client.backup_expiry_preview(args.backup_id, args.confirmation_id)
        return {"backupExpiryPlan": plan.to_dict(), "fingerprint": plan.fingerprint}
    else:
        raise ValueError("private-data access command is invalid")
    return {"fingerprint": plan.fingerprint, field: plan.to_dict()}


def run_private_data_expiry(
    args: Namespace,
    plan: _PrivateDataPlanT,
    *,
    confirm: Callable[..., _PrivateDataRecord],
    expire: Callable[[_PrivateDataPlanT, _RecordT], _PrivateDataRecord],
    read_confirmation: Callable[[Path], _RecordT],
    actor_id: Callable[[], str],
    policy_revision: str,
    refused: str,
) -> dict[str, object]:
    """Require explicit acceptance for confirmation and read a separate record for expiry."""
    if args.action == "backup-expiry-confirm":
        if args.accept_fingerprint != plan.fingerprint:
            raise ValueError(refused)
        confirmation = confirm(
            plan, actor_id=actor_id(), policy_revision=policy_revision
        )
        return {"expiryConfirmation": confirmation.to_dict()}
    confirmation_record = read_confirmation(Path(args.confirmation_file))
    return {"expiryReceipt": expire(plan, confirmation_record).to_dict()}


def run_private_data_restore(
    args: Namespace,
    plan: _PrivateDataPlanT,
    *,
    restore: Callable[[_PrivateDataPlanT], _PrivateDataRestoreOutcome],
    refused: str,
) -> dict[str, object]:
    """Apply the accepted restore plan and project the common command result."""
    if args.accept_fingerprint != plan.fingerprint:
        raise ValueError(refused)
    result = restore(plan)
    return {
        "restore": {
            "backupId": result.backup_id,
            "disposition": result.disposition,
            "restoreId": result.restore_id,
        }
    }


def run_private_data_deletion(
    args: Namespace,
    records: PackageOperatorRecordInput,
    *,
    preview: Callable[[], PluginPrivateDataDeletionPlanV1],
    record: Callable[
        [PluginPrivateDataDeletionPlanV1, PluginPrivateDataDeletionConfirmationV1], object
    ],
    delete: Callable[
        [PluginPrivateDataDeletionPlanV1, PluginPrivateDataDeletionConfirmationV1],
        _PrivateDataRecord,
    ],
    confirmation_prefix: str,
    label: str,
    preview_first: bool,
    installation_key: PluginInstallationKeyV1 | None = None,
) -> dict[str, object]:
    """Confirm the exact preview or execute with a separate durable confirmation."""
    plan = records.read_plan(
        args.plan_file, "plan", PluginPrivateDataDeletionPlanV1.from_dict,
        label=f"{label} preview",
    )
    if installation_key is not None and plan.installation_key != installation_key:
        raise ValueError(f"{label} plan is foreign")
    if args.action == "confirm":
        declined = f"{label} plan was not accepted"
        if preview_first and preview() != plan:
            raise ValueError(f"{label} plan is stale")
        if args.accept_fingerprint != plan.fingerprint:
            raise ValueError(f"{label} fingerprint was not accepted" if preview_first else declined)
        if not preview_first and preview() != plan:
            raise ValueError(declined)
        confirmation = PluginPrivateDataDeletionConfirmationV1(
            plan_fingerprint=plan.fingerprint,
            confirmation_id=confirmation_prefix + secrets.token_hex(16),
        )
        record(plan, confirmation)
        return {"confirmation": confirmation.to_dict()}
    if args.action == "delete":
        confirmation = records.read(
            Path(args.confirmation_file), "confirmation",
            PluginPrivateDataDeletionConfirmationV1.from_dict, label=f"{label} confirmation",
        )
        return {"receipt": delete(plan, confirmation).to_dict()}
    raise ValueError(f"{label} command action is invalid")


def run_private_data_restore_confirmation(
    args: Namespace,
    *,
    target: _RecordT,
    confirm: Callable[[_RecordT], _PrivateDataRecord],
    verify: Callable[[_RecordT, str], _PrivateDataRecord],
) -> dict[str, object]:
    record = (
        confirm(target) if args.action == "restore-confirm"
        else verify(target, args.confirmation_id)
    )
    return {"restoreConfirmation": record.to_dict()}


def package_operator_workspace(value: str, *, not_directory: str) -> Path:
    return require_workspace_directory(value, unavailable=not_directory)


def write_package_operator_result(
    document: dict[str, object],
    *,
    compact: bool = False,
    stream: TextIO | None = None,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
) -> int:
    encoded = json.dumps(
        document,
        ensure_ascii=ensure_ascii,
        sort_keys=sort_keys,
        separators=(",", ":") if compact else None,
    )
    output = sys.stdout if stream is None else stream
    output.write(encoded + "\n")
    return 0


class _PackageRepairOperatorResult(PackageRepairResultPort, Protocol):
    @property
    def committed(self) -> bool: ...

    def to_dict(self) -> dict[str, object]: ...


class _PackageRepairOperatorClient(Protocol):
    def perform(self, action: PackageRepairActionV1, operation_id: str) -> _PackageRepairOperatorResult: ...


def run_package_repair_operator(
    argv: Sequence[str] | None,
    *,
    product_label: str,
    load_client_opener: Callable[[], Callable[[str], _PackageRepairOperatorClient]],
) -> int:
    """Use the installed Product contract for explicit Package repair."""
    parser = ArgumentParser(prog="loushang-package-repair")
    parser.add_argument("--workspace", default=".", help=f"fenced {product_label} workspace")
    actions = parser.add_subparsers(dest="action", required=True)
    help_text = {
        "repair-handoff": "recover one committed Package handoff without general activation",
        "inspect-staging": "activate Product and inspect staging without selecting repair",
        "inspect-published": "inspect a complete published set without selecting repair",
        "repair-staging": "select and execute one staged recovery in this runtime",
        "repair-published": "select and commit one complete published set in this runtime",
        "repair-pinned": "select and execute a pinned attempt before staging",
        "repair-retryable": "select and execute one failed retryable attempt",
        "repair-unstarted": "recover an abandoned claim before Package effects",
        "repair-acquired": "recover an abandoned acquisition or inspection",
        "repair-resolving": "recover an abandoned closure resolution",
        "repair-verified": "recover an abandoned verified closure",
    }
    for name in PACKAGE_REPAIR_ACTIONS_V1:
        action = actions.add_parser(name, help=help_text[name])
        action.add_argument("operation_id", help="exact Package operation ID")
    args = parser.parse_args(argv)
    try:
        client = load_client_opener()(args.workspace)
        result = client.perform(args.action, args.operation_id)
    except (OSError, RuntimeError, ValueError, PackageNotFoundError) as error:
        reason = package_operator_error_code(error, fallback="package_repair_unavailable")
        sys.stderr.write(f"{product_label} Package repair refused: {reason}\n")
        return 1
    write_package_operator_result(result.to_dict())
    return 0 if args.action in PACKAGE_REPAIR_INSPECTIONS_V1 or result.committed else 1


def execute_package_repair_terminal_command(
    workspace: str | Path,
    text: str,
    *,
    open_client: Callable[[str | Path], _PackageRepairOperatorClient],
    result_type: type[_PackageRepairOperatorResult],
) -> HostActionResult:
    """Execute one explicit terminal repair without exposing Product details."""
    from loushang.harness.cli.plugin_management import valid_plugin_terminal_identifier

    tokens = text.split()
    if (
        len(tokens) != 4
        or tokens[0:2] != ["/plugins", "repair-package"]
        or tokens[2] not in PACKAGE_REPAIR_ACTIONS_V1
        or not valid_plugin_terminal_identifier(tokens[3])
    ):
        return HostActionResult(error_message="Usage: /plugins repair-package ACTION OPERATION_ID")
    action, operation_id = tokens[2:]
    try:
        result = open_client(workspace).perform(cast(PackageRepairActionV1, action), operation_id)
        if not isinstance(result, result_type) or result.operation_id != operation_id:
            raise ValueError("Package repair result changed identity")
        if action in PACKAGE_REPAIR_INSPECTIONS_V1:
            if result.staged_node_count is None:
                raise ValueError("Package checkpoint inspection is invalid")
            label = "staging" if action == "inspect-staging" else "published set"
            return HostActionResult(
                status_message=(
                    f"Package {label} {operation_id}: {result.phase}; "
                    f"{result.staged_node_count} staged, "
                    f"{len(result.missing_node_ids)} missing."
                )
            )
        if result.committed:
            return HostActionResult(
                status_message=(
                    f"Package repair committed: {operation_id}; "
                    "new Session required to observe changes."
                )
            )
        code = result.failure_code
        if not is_package_operator_code(code):
            code = "package_repair_not_committed"
        return HostActionResult(
            error_message=f"Package repair refused: {code}; operation {operation_id}"
        )
    except Exception as error:
        code = package_operator_error_code(error, fallback="package_repair_unavailable")
        return HostActionResult(error_message=f"Package repair refused: {code}")


@dataclass(frozen=True, slots=True)
class PackageOperatorRecordInput:
    """Read a bounded command document and verify its embedded record."""

    label: str
    maximum_bytes: int

    def read_plan(
        self, path: str | Path, field: str,
        decode: Callable[[object], _PrivateDataPlanT], *, label: str,
    ) -> _PrivateDataPlanT:
        """Read a plan and check the fingerprint in its command envelope."""
        return self.read(
            Path(path), field, decode, label=label, fingerprint=attrgetter("fingerprint"),
        )

    def read(
        self,
        path: Path,
        field: str,
        decode: Callable[[object], _RecordT],
        *,
        label: str,
        fingerprint: Callable[[_RecordT], str] | None = None,
    ) -> _RecordT:
        with path.open("rb") as handle:
            raw = handle.read(self.maximum_bytes + 1)
        if len(raw) > self.maximum_bytes:
            raise ValueError(f"{self.label} input is too large")
        document = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_json_object_hook(
                lambda: f"{self.label} has duplicate JSON keys"
            ),
        )
        expected = {field} if fingerprint is None else {field, "fingerprint"}
        if type(document) is not dict or set(document) != expected:
            raise ValueError(f"{label} document is invalid")
        record = decode(document[field])
        if fingerprint is not None and document["fingerprint"] != fingerprint(record):
            raise ValueError(f"{label} fingerprint changed")
        return record


@dataclass(frozen=True, slots=True)
class PrivateDataOperatorProfile(
    PackageOperatorRecordInput, Generic[_RestoreWireT, _ExpiryWireT, _RecordT]
):
    """Read the same operator documents through either native Product route."""

    installation_label: str
    restore_plan_type: type[_RestoreWireT]
    expiry_plan_type: type[_ExpiryWireT]
    decode_expiry_confirmation: Callable[[object], _RecordT]
    deletion_policy_revision: str
    expiry_policy_revision: str
    deletion_confirmation_prefix: str

    @property
    def restore_refused(self) -> str:
        return f"{self.installation_label} restore plan was not accepted"

    @property
    def expiry_refused(self) -> str:
        return f"{self.installation_label} backup expiry plan was not accepted"

    def read_restore(
        self, path: str | Path, *, installation: PluginInstallationKeyV1 | None = None,
    ) -> _RestoreWireT:
        plan = self.read_plan(
            path, "restorePlan", self.restore_plan_type.from_dict,
            label=f"{self.installation_label} restore preview",
        )
        if installation is not None:
            self.restore_plan_type._require_binding(
                plan, key=lambda: installation, invalid=self.restore_refused,
            )
        return plan

    def read_windows_restore_confirmation_target(self, args: Namespace) -> _RestoreWireT:
        if args.plan_file is None:
            raise ValueError(f"Windows {self.installation_label} restore confirmation needs its plan")
        return self.restore_plan_type._require_binding(
            self.read_restore(args.plan_file), backup_id=args.backup_id,
            invalid=f"Windows {self.installation_label} restore plan is foreign",
        )

    def read_expiry(
        self, path: str | Path, *, installation: PluginInstallationKeyV1 | None = None,
    ) -> _ExpiryWireT:
        plan = self.read_plan(
            path, "backupExpiryPlan", self.expiry_plan_type.from_dict,
            label=f"{self.installation_label} backup expiry preview",
        )
        if installation is not None:
            self.expiry_plan_type.require_installation(plan, installation, label=self.installation_label)
        return plan

    def read_expiry_confirmation(self, path: Path) -> _RecordT:
        return self.read(
            path, "expiryConfirmation", self.decode_expiry_confirmation,
            label=f"{self.installation_label} backup expiry confirmation",
        )


_CODING_ARCH_PRIVATE_DATA_RECORDS = PrivateDataOperatorProfile(
    label="Coding private-data command",
    maximum_bytes=16 * 1024,
    installation_label="Coding Arch",
    restore_plan_type=CodingArchPrivateDataRestorePlanV1,
    expiry_plan_type=CodingArchPrivateDataBackupExpiryPlanV1,
    decode_expiry_confirmation=CodingArchPrivateDataBackupExpiryConfirmationV1.from_dict,
    deletion_policy_revision="coding-arch-private-data-cli:1",
    expiry_policy_revision="coding-arch-backup-expiry-cli:1",
    deletion_confirmation_prefix="arch-private-data:",
)



def run_package_operator_command(
    workspace: str,
    execute: Callable[[Path], dict[str, object] | int],
    *,
    not_directory: str,
    refused: str,
    failure_reason: Callable[[Exception], object] | str | None = None,
    compact: bool = False,
) -> int:
    """Run an admitted command and publish any result it has not emitted yet."""
    try:
        resolved = package_operator_workspace(workspace, not_directory=not_directory)
        document = execute(resolved)
    except (OSError, RuntimeError, ValueError, PackageNotFoundError) as error:
        reason: object = error if failure_reason is None else failure_reason
        if callable(failure_reason):
            reason = failure_reason(error)
        sys.stderr.write(f"{refused}: {reason}\n")
        return 1
    if isinstance(document, int):
        return document
    return write_package_operator_result(document, compact=compact)


def preflight_product_package_wheels(
    args: AgentCliArgs | None,
    *,
    cwd: str | Path | None,
    require_workspace: Callable[[Path], None],
    stderr: TextIO,
) -> int | None:
    """Check a Wheel install or update before CLI preparation can write state."""
    if args is None or not any(
        Path(source).suffix == ".whl"
        for source in (*args.install_packages, *args.update_packages)
    ):
        return None
    try:
        workspace = Path(cwd or args.cwd or Path.cwd()).expanduser().resolve(strict=True)
        require_workspace(workspace)
    except (OSError, RuntimeError, ValueError) as error:
        stderr.write(f"Error: {error}\n")
        return 1
    return None


def accepts_fenced_package_cli_scope(action: str, scope: str, stderr: TextIO) -> bool:
    """An explicitly fenced CLI operation is scoped to its Product workspace."""
    if scope == "project":
        return True
    stderr.write(f"Error: Fenced Product {action} requires --package-scope project\n")
    return False


class _AdmittedPackageWheel(Protocol):
    @property
    def wheel_filename(self) -> str: ...

    @property
    def plugin_id(self) -> str: ...

    @property
    def artifact_digest(self) -> str: ...

    @property
    def version(self) -> str: ...


class _PackageChangeOutput(Protocol):
    def unstarted(self, error: BaseException) -> None: ...

    def package_success(
        self, action: Literal["install", "update"], wheel: _AdmittedPackageWheel,
        record: PackageProductLifecycleRecordV1,
    ) -> None: ...

    def package_failure(
        self, operation_id: str, error_code: str, evidence: PackageChangeFailureEvidence,
    ) -> None: ...


def run_fenced_package_changes(
    sources: Sequence[str],
    *,
    action: Literal["install", "update"],
    admit_source: Callable[[Path], _AdmittedPackageWheel],
    open_application: Callable[[], FencedOrdinaryProductApplication],
    management: FencedProductManagementApplication,
    product_id: str,
    operation_prefix: str,
    runtime_prefix: str,
    output: _PackageChangeOutput,
    check: Callable[[], None] | None = None,
    started: Callable[[str], None] | None = None,
    before_route: Callable[[FencedOrdinaryProductApplication, str, str], None] | None = None,
    entrypoint: Literal["cli", "session"] = "cli",
) -> int:
    """Admit the batch, then settle each routed operation within its own runtime."""
    from loushang.harness.package_product._plugin_bootstrap import route_project_package
    from loushang.harness.package_product.product_runtime import (
        hold_local_wheel_product_runtime,
    )

    operation_id: str | None = None
    try:
        if check is not None:
            check()
        admitted = tuple(admit_source(Path(raw)) for raw in sources)
        if check is not None:
            check()
        with closing(open_application()) as owner:
            product = owner.runtime_owner.product_owner
            for wheel in admitted:
                operation_id = f"{operation_prefix}{action}:{secrets.token_hex(16)}"
                if started is not None:
                    started(operation_id)
                with hold_local_wheel_product_runtime(
                    product,
                    product_id=product_id,
                    session_id=f"{runtime_prefix}{secrets.token_hex(16)}",
                ) as runtime:
                    if check is not None:
                        check()
                    source = str(owner.epoch_runtime.control_root / "product-sources" / wheel.wheel_filename)
                    if before_route is not None:
                        before_route(owner, operation_id, source)
                    outcome = route_project_package(
                        runtime,
                        operation_id=operation_id,
                        action=action,
                        source=source,
                        entrypoint=entrypoint,
                    )
                record = outcome.record
                if not outcome.handled or record is None:
                    raise RuntimeError(f"Package Product {action} was not handled")
                if record.lifecycle == "failed":
                    output.package_failure(
                        operation_id,
                        record.failure_code or "package_operation_failed",
                        management.observe_package_change_failure(operation_id),
                    )
                    return 1
                output.package_success(action, wheel, record)
            return 0
    except (OSError, RuntimeError, ValueError) as error:
        if operation_id is None:
            output.unstarted(error)
        else:
            output.package_failure(
                operation_id,
                package_operator_error_code(error, fallback="package_operation_incomplete"),
                management.observe_package_change_failure(operation_id),
            )
        return 1


@dataclass(frozen=True, slots=True)
class FencedPackageOperatorOutput:
    """Render the Package and Desired State owner evidence used by the CLI."""

    program: str
    explain_command: tuple[str, ...]
    repair_handoff_command: tuple[str, ...]
    repair_desired_command: tuple[str, ...]
    gc_command: tuple[str, ...]
    stdout: TextIO
    stderr: TextIO

    def _list_plugins(self) -> list[str]:
        return [self.program, "--list-plugins", "--list-plugins-format", "json"]

    def _write(
        self, document: dict[str, object], *, failure: bool = False, sort_keys: bool = False
    ) -> None:
        write_package_operator_result(
            document,
            stream=self.stderr if failure else self.stdout,
            ensure_ascii=False,
            sort_keys=sort_keys,
        )

    def unstarted(self, error: BaseException) -> None:
        self.stderr.write(f"Error: {error}\n")

    def package_success(
        self,
        action: Literal["install", "update"],
        wheel: _AdmittedPackageWheel,
        record: PackageProductLifecycleRecordV1,
    ) -> None:
        next_commands = [
            " ".join(self._list_plugins()),
            " ".join((*self.explain_command, record.operation_id)),
        ]
        if action == "install":
            next_commands.insert(0, f"{self.program} --enable-plugin {wheel.plugin_id}")
        self._write(
            {
                "command": f"{action}_package",
                "operationKind": "A2",
                "pluginId": wheel.plugin_id,
                "sourceSha256": wheel.artifact_digest,
                "stage": "package_operation_recorded",
                "record": record.to_dict(),
                "nextCommands": next_commands,
            }
        )

    def package_failure(
        self,
        operation_id: str,
        error_code: str,
        evidence: PackageChangeFailureEvidence,
    ) -> None:
        next_commands = [[*self.explain_command, operation_id], self._list_plugins()]
        if evidence.stage == "desired_committed":
            next_commands.append([*self.repair_handoff_command, operation_id])
        self.stderr.write(f"Error: {error_code} (Package operation: {operation_id})\n")
        self._write(
            {
                "operationKind": "A2",
                "operationId": operation_id,
                "stage": evidence.stage,
                "desiredInventoryRevision": evidence.desired_inventory_revision,
                "committedRevision": evidence.committed_revision,
                "handoffReceiptId": evidence.handoff_receipt_id,
                "handoffEvidence": evidence.handoff_evidence,
                "joinStatus": evidence.join_status,
                "nextCommands": next_commands,
            },
            failure=True,
            sort_keys=True,
        )

    def removal_success(
        self,
        plugin_id: str,
        operation_id: str,
        installed: PluginManagementInstallationViewV1 | None,
    ) -> None:
        self._write(
            {
                "command": "uninstall_package",
                "operationKind": "A1",
                "stage": "desired_absent",
                "retirementStatus": (
                    {
                        "evidence": "observed",
                        "retirementStates": list(installed.retirement_states),
                        "cleanupDebtIds": list(installed.cleanup_debt_ids),
                        "unknownDimensions": list(installed.unknown_dimensions),
                    }
                    if installed is not None
                    else {"evidence": "not_checked"}
                ),
                "gcStatus": "not_checked",
                "nextCommands": [self._list_plugins()],
                "gcStatusCommand": [*self.gc_command, "list"],
                "gcPrepareCommand": [*self.gc_command, "prepare"],
                "gcStatusPrerequisite": "close_active_sessions_and_prepare_gc",
                "record": {
                    "pluginId": plugin_id,
                    "desiredState": "absent",
                    "operationId": operation_id,
                },
            }
        )

    def removal_failure(
        self,
        operation_id: str,
        evidence: PackageRemovalFailureEvidence,
        *,
        expected_actor_id: str,
    ) -> None:
        next_commands = [[*self.explain_command, operation_id], self._list_plugins()]
        if evidence.pending_operation and evidence.actor_id == expected_actor_id:
            next_commands.append([*self.repair_desired_command, operation_id])
        committed = evidence.committed_revision is not None
        self.stderr.write(
            f"Error: plugin_uninstall_incomplete (Desired operation: {operation_id})\n"
        )
        self._write(
            {
                "operationKind": "A1",
                "operationId": operation_id,
                "actorId": evidence.actor_id,
                "operationStatus": evidence.operation_status,
                "stage": "desired_absent" if committed else "unknown",
                "desiredInventoryRevision": evidence.committed_revision,
                "retirementEvidence": (
                    "incomplete" if committed and evidence.pending_operation else "not_checked"
                ),
                "nextCommands": next_commands,
            },
            failure=True,
        )


def run_fenced_package_removals(
    plugin_ids: Sequence[str],
    *,
    application: FencedProductManagementApplication,
    authority: PluginDesiredCommandAuthorityV1,
    max_attempts: int,
    operation_id_for_revision: Callable[[str, int], str],
    output: FencedPackageOperatorOutput,
) -> int:
    """Remove each exact selection and report any surviving operation evidence."""
    from loushang.harness.plugin_management.application import PluginManagementQueryV1
    from loushang.harness.plugin_management.desired_command import (
        PluginPackageRemovalAttempt,
        remove_installed_plugin_package,
    )

    ports = application.bind_ports()
    attempt = PluginPackageRemovalAttempt()
    try:
        for plugin_id in plugin_ids:
            attempt = PluginPackageRemovalAttempt()
            correlation_id = f"cli:uninstall-package:{plugin_id}"
            installed = remove_installed_plugin_package(
                ports,
                attempt,
                query=PluginManagementQueryV1(
                    correlation_id=f"{correlation_id}:query",
                    product_id=authority.product_id,
                    installation_scope=authority.installation_scope,
                    scope_id=authority.scope_id,
                    plugin_ids=(plugin_id,),
                ),
                correlation_id=correlation_id,
                actor_id=authority.actor_id,
                policy_revision=authority.policy_revision,
                max_attempts=max_attempts,
                operation_id_for_revision=partial(operation_id_for_revision, plugin_id),
            )
            assert attempt.operation_id is not None
            output.removal_success(plugin_id, attempt.operation_id, installed)
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        operation_id = attempt.operation_id
        if operation_id is None:
            output.unstarted(error)
        else:
            evidence = application.observe_package_removal_failure(
                ports, operation_id, pending_operation=attempt.pending
            )
            output.removal_failure(
                operation_id, evidence, expected_actor_id=authority.actor_id
            )
        return 1


_FencedCliLayoutT = TypeVar("_FencedCliLayoutT", bound="_FreshWorkspaceLayout")


@dataclass(frozen=True, slots=True)
class FencedPackageCliRoutes(Generic[_FencedCliLayoutT]):
    """Bind one-shot CLI operations to an existing fenced Product owner."""

    product_id: str
    product_bootstrap: FreshProductBootstrap[_FencedCliLayoutT, Any, Any]
    management: WorkspacePluginManagementCli[_FencedCliLayoutT]
    operation_prefix: str
    runtime_prefix: str
    removal_namespace: str
    removal_max_attempts: int
    program: str
    repair_program: str
    gc_program: str

    def resolve_layout(self, workspace: Path) -> _FencedCliLayoutT:
        return self.management.resolve_layout(workspace)

    def require_workspace(self, workspace: Path, *, services: object | None) -> None:
        """Keep Wheel preflight read-only until the Product admits its storage."""
        from loushang.harness.config.agent import SettingsManager

        layout = self.resolve_layout(workspace)
        if not self.management.fenced_product_exists(layout):
            settings = getattr(services, "settings_manager", None)
            self.product_bootstrap.cutover.inputs.require_unopened(
                layout, workspace=workspace,
                settings_manager=settings if isinstance(settings, SettingsManager) else None,
            )

    def run_selected(
        self,
        layout: _FencedCliLayoutT,
        args: AgentCliArgs,
        *,
        workspace: Path,
        stdout: TextIO,
        stderr: TextIO,
    ) -> int | None:
        """Dispatch a selected fenced mutation before Session startup."""
        if not self.management.fenced_product_exists(layout):
            return None
        changes: tuple[tuple[Literal["install", "update"], tuple[str, ...]], ...] = (
            ("install", args.install_packages),
            ("update", args.update_packages),
        )
        for action, sources in changes:
            if sources:
                return self.change(
                    layout, action=action, sources=sources, workspace=workspace,
                    scope=args.package_scope, stdout=stdout, stderr=stderr,
                )
        if args.uninstall_packages:
            return self.remove(
                layout, plugin_ids=args.uninstall_packages, workspace=workspace,
                scope=args.package_scope, stdout=stdout, stderr=stderr,
            )
        return None

    def change(
        self, layout: _FencedCliLayoutT, *,
        action: Literal["install", "update"], workspace: Path, sources: Sequence[str],
        scope: str, stdout: TextIO, stderr: TextIO,
    ) -> int:
        if not accepts_fenced_package_cli_scope(action, scope, stderr):
            return 1
        return self._change(
            layout, action=action, sources=sources, workspace=workspace,
            output=self.output(workspace, stdout, stderr),
        )

    def change_terminal(
        self, workspace: Path, action: Literal["install", "update"],
        source: Path, check: Callable[[], None], *, expected_digest: str | None = None,
    ) -> HostActionResult:
        """Use only an existing fenced owner and return evidence after it closes."""
        from loushang.harness.cli._plugin_center import TerminalPackageOutput

        output = TerminalPackageOutput(pinned=expected_digest is not None)
        try:
            check()
            layout = self.resolve_layout(workspace)
            if (
                os.name != "posix"
                or not self.management.matches_layout(workspace, layout)
                or not self.management.fenced_product_exists(layout)
            ):
                return HostActionResult(
                    error_message="Local Wheel changes require a fenced POSIX workspace."
                )
            self._change(
                layout, action=action, sources=(str(source),), workspace=workspace,
                output=output, check=check, started=output.started, entrypoint="session",
                expected_digest=expected_digest,
            )
        except Exception:
            return output.incomplete()
        return output.result or output.incomplete()

    def _change(
        self, layout: _FencedCliLayoutT, *,
        action: Literal["install", "update"], workspace: Path, sources: Sequence[str],
        output: _PackageChangeOutput, check: Callable[[], None] | None = None,
        started: Callable[[str], None] | None = None,
        entrypoint: Literal["cli", "session"] = "cli",
        expected_digest: str | None = None,
        before_route: Callable[[FencedOrdinaryProductApplication, str, str], None] | None = None,
    ) -> int:
        catalogs = self.product_bootstrap.source_catalogs
        return run_fenced_package_changes(
            sources,
            action=action,
            admit_source=partial(
                catalogs.capture_inert_posix, lifecycle=layout, catalog=catalogs.data.for_roots,
                expected_digest=expected_digest,
            ),
            open_application=partial(self.product_bootstrap.open_installed_application, layout, workspace=workspace),
            management=self.management.bind_fenced_owner(layout, check),
            product_id=self.product_id,
            operation_prefix=self.operation_prefix if entrypoint == "cli" else self.operation_prefix + "tui-",
            runtime_prefix=self.runtime_prefix if entrypoint == "cli" else self.operation_prefix + "tui:",
            output=output, check=check, started=started, entrypoint=entrypoint, before_route=before_route,
        )

    def remove(
        self, layout: _FencedCliLayoutT, *,
        workspace: Path, plugin_ids: Sequence[str], scope: str, stdout: TextIO, stderr: TextIO,
    ) -> int:
        if not accepts_fenced_package_cli_scope("uninstall", scope, stderr):
            return 1
        return run_fenced_package_removals(
            plugin_ids,
            application=self.management.bind_fenced_owner(layout, None),
            authority=self.management.make_profile(layout).desired_authority(),
            max_attempts=self.removal_max_attempts,
            operation_id_for_revision=partial(self.removal_operation_id, layout.scope_id),
            output=self.output(workspace, stdout, stderr),
        )

    def output(self, workspace: Path, stdout: TextIO, stderr: TextIO) -> FencedPackageOperatorOutput:
        workspace_args = ("--workspace", str(workspace))
        return FencedPackageOperatorOutput(
            program=self.program,
            explain_command=(self.program, "--explain-plugin-operation"),
            repair_handoff_command=(self.repair_program, *workspace_args, "repair-handoff"),
            repair_desired_command=(self.program, "--repair-plugin-desired-operation"),
            gc_command=(self.gc_program, *workspace_args),
            stdout=stdout,
            stderr=stderr,
        )

    def removal_operation_id(self, scope_id: str, plugin_id: str, revision: int) -> str:
        identity = sha256(f"{self.removal_namespace}{scope_id}:{plugin_id}:{revision}".encode())
        return f"cli-product-uninstall:{identity.hexdigest()}"


def package_source_denial_reason(source: str) -> str | None:
    """Apply the standard Package policy to an explicit CLI source."""
    from loushang.harness.resources.packages.security import PackageSecurityPolicy

    decision = PackageSecurityPolicy().evaluate_package_source(source)
    if decision.disposition == "deny":
        return decision.reason or "Package source denied by policy."
    return None


def record_cli_package_source_denial(
    services: object, package_source: str, reason: str | None,
) -> None:
    """Use the same service-owned diagnostic for both CLI Package entry paths."""
    from loushang.harness.resources.packages.catalog_diagnostics import (
        record_package_source_policy_denial,
    )

    record_package_source_policy_denial(
        getattr(services, "diagnostics_service", None),
        package_source=package_source,
        reason=reason,
    )


class PackageLifecycleError(RuntimeError):
    """Raised when a package lifecycle operation cannot be completed."""

    def __init__(
        self,
        message: str,
        *,
        outputs: tuple[dict[str, object], ...] = (),
    ) -> None:
        super().__init__(message)
        self.outputs = outputs


@dataclass(frozen=True, slots=True)
class PackageLifecycleRequest:
    """Product-neutral package lifecycle inputs."""

    install: tuple[str, ...] = ()
    materialize: tuple[str, ...] = ()
    update: tuple[str, ...] = ()
    remove: tuple[str, ...] = ()
    uninstall: tuple[str, ...] = ()
    check_updates: bool = False
    update_all: bool = False
    scope: str = "global"

    @property
    def has_operations(self) -> bool:
        return bool(
            self.install
            or self.materialize
            or self.update
            or self.remove
            or self.uninstall
            or self.check_updates
            or self.update_all
        )


@dataclass(frozen=True, slots=True)
class PackageLifecycleResult:
    """Structured operation outputs; a Product chooses the wire formatter."""

    outputs: tuple[dict[str, object], ...] = ()


async def run_package_lifecycle(
    session: object,
    request: PackageLifecycleRequest,
    *,
    evaluate_install_source: Callable[[str], str | None] | None = None,
    on_policy_denied: Callable[[str, str | None], None] | None = None,
) -> PackageLifecycleResult:
    """Run package operations against an injected session capability.

    The runtime owns operation ordering and error semantics. Product code owns
    source policy and serializes the returned output records.
    """

    outputs: list[dict[str, object]] = []

    for source in request.install:
        if evaluate_install_source is not None:
            reason = evaluate_install_source(source)
            if reason is not None:
                if on_policy_denied is not None:
                    on_policy_denied(source, reason)
                raise PackageLifecycleError(reason, outputs=tuple(outputs))
        record = await _invoke_source_operation(
            session,
            command="install_package",
            source=source,
            scope=request.scope,
            outputs=outputs,
        )
        outputs.append(_record_output("install_package", record, outputs=outputs))

    for command, method_name in (
        ("check_package_updates", "check_package_updates"),
        ("update_packages", "update_packages"),
    ):
        if (command == "check_package_updates" and not request.check_updates) or (
            command == "update_packages" and not request.update_all
        ):
            continue
        records = await _invoke_operation(
            session,
            command=method_name,
            scope=request.scope,
            outputs=outputs,
        )
        if command == "update_packages" and isinstance(records, list):
            _raise_for_failed_records(records, outputs=outputs)
        outputs.append({"command": command, "records": records})

    for command, sources in (
        ("materialize_package", request.materialize),
        ("update_package", request.update),
        ("remove_package", request.remove),
        ("uninstall_package", request.uninstall),
    ):
        for source in sources:
            record = await _invoke_source_operation(
                session,
                command=command,
                source=source,
                scope=request.scope,
                outputs=outputs,
            )
            outputs.append(_record_output(command, record, outputs=outputs))

    return PackageLifecycleResult(tuple(outputs))


async def _invoke_source_operation(
    session: object,
    *,
    command: str,
    source: str,
    scope: str,
    outputs: Sequence[dict[str, object]],
) -> object:
    try:
        product_route_required = _product_route_required(session)
        executor = getattr(session, "execute_package_lifecycle", None)
        if product_route_required and not callable(executor):
            raise PackageLifecycleError("Package Product lifecycle executor is unavailable")
        if callable(executor):
            action = _lifecycle_action(command)
            canonicalize_package_product_scope(scope)
            result = executor(
                action,
                source,
                entrypoint="cli",
                operation_id=uuid4().hex,
                scope=scope,
            )
        else:
            method = _require_method(
                session,
                "uninstall_package_async"
                if command == "uninstall_package"
                else command,
                fallback=command if command == "uninstall_package" else None,
            )
            result = (
                method(source, scope=scope)
                if command in {"install_package", "uninstall_package"}
                else method(source)
            )
        if inspect.isawaitable(result):
            return await result
    except PackageLifecycleError as error:
        error = PackageLifecycleError(str(error), outputs=tuple(outputs))
        raise error from None
    except Exception as error:
        raise PackageLifecycleError(str(error), outputs=tuple(outputs)) from error
    return result


def _lifecycle_action(command: str) -> PackageProductLifecycleAction:
    actions: dict[str, PackageProductLifecycleAction] = {
        "install_package": "install",
        "materialize_package": "materialize",
        "update_package": "update",
        "remove_package": "remove",
        "uninstall_package": "uninstall",
    }
    try:
        return actions[command]
    except KeyError as exc:
        raise PackageLifecycleError(
            f"Unsupported Package lifecycle command: {command}"
        ) from exc


def _product_route_required(session: object) -> bool:
    mode = getattr(session, "package_product_lifecycle_mode", "legacy")
    binding = getattr(session, "package_product_binding_id", None)
    if (
        mode not in {"legacy", "dark", "enforced"}
        or (binding is not None and (not isinstance(binding, str) or not binding))
        or (mode == "enforced" and binding is None)
    ):
        raise PackageLifecycleError("Package Product lifecycle executor is unavailable")
    return binding is not None


async def _invoke_operation(
    session: object,
    *,
    command: str,
    scope: str,
    outputs: Sequence[dict[str, object]],
) -> object:
    try:
        product_route_required = _product_route_required(session)
        collection = getattr(session, "execute_package_lifecycle_collection", None)
        if product_route_required and not callable(collection):
            raise PackageLifecycleError("Package Product collection executor is unavailable")
        if command in {"update_packages", "check_package_updates"} and callable(
            collection
        ):
            canonicalize_package_product_scope(scope)
            result = collection(
                "update" if command == "update_packages" else "check",
                entrypoint="cli",
                operation_id=uuid4().hex,
                scope=scope,
            )
        else:
            method = _require_method(session, command)
            result = method()
        if inspect.isawaitable(result):
            return await result
    except PackageLifecycleError as error:
        error = PackageLifecycleError(str(error), outputs=tuple(outputs))
        raise error from None
    except Exception as error:
        raise PackageLifecycleError(str(error), outputs=tuple(outputs)) from error
    return result


def _require_method(
    session: object,
    command: str,
    *,
    fallback: str | None = None,
) -> Callable[..., object]:
    method = getattr(session, command, None)
    if not callable(method) and fallback is not None:
        method = getattr(session, fallback, None)
    if not callable(method):
        exposed_name = fallback or command
        raise PackageLifecycleError(f"{exposed_name} is not available.")
    return method


def _record_output(
    command: str,
    record: object,
    *,
    outputs: Sequence[dict[str, object]],
) -> dict[str, object]:
    failure = package_lifecycle_failure(record)
    if failure is not None:
        raise PackageLifecycleError(failure, outputs=tuple(outputs))
    return {"command": command, "record": record}


def _raise_for_failed_records(
    records: Sequence[object], *, outputs: list[dict[str, object]]
) -> None:
    for record in records:
        failure = package_lifecycle_failure(record)
        if failure is not None:
            raise PackageLifecycleError(failure, outputs=tuple(outputs))


def package_lifecycle_failure(record: object) -> str | None:
    """Return a stable message for a failed lifecycle record, if present."""

    if not isinstance(record, Mapping) or record.get("lifecycle") != "failed":
        return None
    message = record.get("errorMessage", record.get("error_message"))
    return (
        str(message)
        if isinstance(message, str) and message
        else "Package lifecycle failed."
    )


__all__ = [
    "PackageLifecycleError",
    "PackageLifecycleRequest",
    "PackageLifecycleResult",
    "package_lifecycle_failure",
    "run_package_lifecycle",
]
