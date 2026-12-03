"""Explicit local-operator command for Coding Arch Installation data."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from functools import partial
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from loushang.coding.package.installation_private_data import (
    _ARCH_PLUGIN_ID as _PLUGIN_ID,
)
from loushang.coding.package.installation_private_data import (
    coding_arch_workspace_installation_key,
)
from loushang.coding.package.private_data_backup_expiry import (
    CodingArchPrivateDataBackupExpiryOwner,
    CodingArchPrivateDataBackupExpiryPlanV1,
)
from loushang.coding.package.private_data_backup_expiry_journal import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
)
from loushang.coding.package.private_data_backup_expiry_records import (
    require_expiry_plan_installation,
)
from loushang.coding.package.private_data_backup_sdk import (
    open_coding_arch_private_data_backup_client,
)
from loushang.coding.package.private_data_deletion_journal import (
    CodingArchPrivateDataDeletionJournal,
)
from loushang.coding.package.private_data_deletion_owner import (
    CodingArchPrivateDataDeletionOwner,
)
from loushang.coding.package.private_data_restore import (
    CodingArchPrivateDataRestoreOwner,
    CodingArchPrivateDataRestorePlanV1,
)
from loushang.coding.package.private_data_windows_backup_client import (
    CodingWindowsArchBackupCandidateClientV1,
    open_coding_windows_arch_backup_candidate_client,
)
from loushang.coding.package.product_runtime import _open_installed_product
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.cli.package_lifecycle import (
    PackageOperatorRecordInput,
    run_private_data_deletion,
    run_private_data_expiry,
    run_private_data_operator,
    run_private_data_restore,
    run_windows_private_data_action,
)
from loushang.harness.package_product._private_data_custody import (
    hold_posix_private_data_product,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionCoordinator,
)
from loushang.harness.plugin_management.private_data_deletion_journal import (
    bind_private_data_journals,
)

_POLICY_REVISION = "coding-arch-private-data-cli:1"
_EXPIRY_POLICY_REVISION = "coding-arch-backup-expiry-cli:1"
_MAX_INPUT_BYTES = 16 * 1024
_RECORD_INPUT = PackageOperatorRecordInput(
    label="Coding private-data command", maximum_bytes=_MAX_INPUT_BYTES
)
_DELETION_LABEL = "Coding private-data"
_DELETION_CONFIRMATION_PREFIX = "arch-private-data:"
_RESTORE_REFUSED = "Coding Arch restore plan was not accepted"
_EXPIRY_REFUSED = "Coding Arch backup expiry plan was not accepted"
_WINDOWS_ACTOR = "local-operator:windows-private-data-cli"


def _platform() -> Literal["posix", "windows"] | None:
    if os.name == "nt":
        return "windows"
    if os.name == "posix" and sys.platform.startswith("linux"):
        return "posix"
    return None


def main(argv: Sequence[str] | None = None) -> int:
    return run_private_data_operator(
        argv,
        product_label="Coding",
        installation_name="Arch",
        plugin_id=_PLUGIN_ID,
        platform=_platform,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        open_posix=open_coding_arch_private_data_backup_client,
        open_windows=lambda workspace, layout: open_coding_windows_arch_backup_candidate_client(
            workspace, layout=layout, runtime_version=version("loushang")
        ),
        run_posix_action=_run_posix_product_action,
        run_windows_action=_run_windows_action,
    )


def _run_posix_product_action(
    workspace: Path,
    layout: CodingPluginLifecycleStateLayout,
    args: argparse.Namespace,
) -> dict[str, object]:
    with hold_posix_private_data_product(
        _open_installed_product(layout, workspace=workspace),
        error="Coding private-data Product owner is unsupported",
    ) as product:
        if args.action == "restore":
            key = coding_arch_workspace_installation_key(layout.scope_id)
            restore_owner = CodingArchPrivateDataRestoreOwner(layout, product)
            plan = _read_restore_plan(args.plan_file)
            CodingArchPrivateDataRestorePlanV1._require_binding(
                plan, key=lambda: key, invalid=_RESTORE_REFUSED,
            )
            return run_private_data_restore(
                args, plan,
                restore=lambda accepted: restore_owner._restore(
                    key, accepted.backup_id, expected_plan=accepted, operator_submission=True
                ),
                refused=_RESTORE_REFUSED,
            )
        if args.action in {"backup-expiry-confirm", "backup-expire"}:
            key = coding_arch_workspace_installation_key(layout.scope_id)
            expiry_plan = _read_expiry_plan(args.plan_file)
            require_expiry_plan_installation(expiry_plan, key)
            expiry_owner = CodingArchPrivateDataBackupExpiryOwner(layout, product)
            return _run_expiry_command(
                args, expiry_plan, confirm=expiry_owner.confirm, expire=expiry_owner.expire,
                actor_id=lambda: f"local-uid:{os.geteuid()}",
            )
        return _run_deletion(layout, product, args)


def _run_windows_action(
    client: CodingWindowsArchBackupCandidateClientV1,
    args: argparse.Namespace,
) -> dict[str, object]:
    return run_windows_private_data_action(
        client, args,
        records=_RECORD_INPUT,
        read_restore=_read_restore_plan,
        read_confirmation_target=_read_windows_restore_plan,
        read_expiry=_read_expiry_plan,
        read_expiry_confirmation=_read_expiry_confirmation,
        restore_refused=_RESTORE_REFUSED,
        expiry_refused=_EXPIRY_REFUSED,
        actor_id=_WINDOWS_ACTOR,
        expiry_policy_revision=_EXPIRY_POLICY_REVISION,
        deletion_policy_revision=_POLICY_REVISION,
        deletion_confirmation_prefix=_DELETION_CONFIRMATION_PREFIX,
        label=_DELETION_LABEL,
    )


def _read_windows_restore_plan(
    args: argparse.Namespace,
) -> CodingArchPrivateDataRestorePlanV1:
    if args.plan_file is None:
        raise ValueError("Windows Coding Arch restore confirmation needs its plan")
    return CodingArchPrivateDataRestorePlanV1._require_binding(
        _read_restore_plan(args.plan_file), backup_id=args.backup_id,
        invalid="Windows Coding Arch restore plan is foreign",
    )


def _run_deletion(
    layout: CodingPluginLifecycleStateLayout,
    product: PosixLocalWheelProductSessionOwner,
    args: argparse.Namespace,
) -> dict[str, object]:
    product.assert_root_gc_authority_current()
    confirmations, deletion = bind_private_data_journals(
        product.state_root, CodingArchPrivateDataDeletionJournal,
    )
    domain_owner = CodingArchPrivateDataDeletionOwner(layout, product, confirmations, deletion)
    coordinator = PluginPrivateDataDeletionCoordinator(
        domain_owner, confirmation_authority=confirmations
    )
    key = coding_arch_workspace_installation_key(layout.scope_id)
    return run_private_data_deletion(
        args, _RECORD_INPUT,
        preview=lambda: coordinator.preview(key),
        record=lambda plan, confirmation: confirmations.record_confirmation(
            plan,
            confirmation,
            actor_id=f"local-uid:{os.geteuid()}",
            policy_revision=_POLICY_REVISION,
        ),
        delete=coordinator.delete,
        confirmation_prefix=_DELETION_CONFIRMATION_PREFIX,
        label=_DELETION_LABEL,
        preview_first=True,
        installation_key=key,
    )


_read_restore_plan = partial(
    _RECORD_INPUT.read_plan, field="restorePlan",
    decode=CodingArchPrivateDataRestorePlanV1.from_dict, label="Coding Arch restore preview",
)
_read_expiry_plan = partial(
    _RECORD_INPUT.read_plan, field="backupExpiryPlan",
    decode=CodingArchPrivateDataBackupExpiryPlanV1.from_dict,
    label="Coding Arch backup expiry preview",
)
_read_expiry_confirmation = partial(
    _RECORD_INPUT.read, field="expiryConfirmation",
    decode=CodingArchPrivateDataBackupExpiryConfirmationV1.from_dict,
    label="Coding Arch backup expiry confirmation",
)


_run_expiry_command = partial(
    run_private_data_expiry,
    read_confirmation=_read_expiry_confirmation,
    policy_revision=_EXPIRY_POLICY_REVISION,
    refused=_EXPIRY_REFUSED,
)


if __name__ == "__main__":
    raise SystemExit(main())
