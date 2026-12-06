"""Explicit local-operator command for Coding Arch Installation data."""

from __future__ import annotations

import os
import sys
from collections.abc import Sequence
from functools import partial
from importlib.metadata import version

from loushang.coding.package.private_data_backup_sdk import (
    open_coding_arch_private_data_backup_client,
)
from loushang.coding.package.private_data_windows_backup_client import (
    open_coding_windows_arch_backup_candidate_client,
)
from loushang.coding.package.product_runtime import _open_installed_product
from loushang.harness.cli.package_lifecycle import (
    PrivateDataOperatorProfile,
    private_data_operator_platform,
    run_posix_private_data_action,
    run_private_data_operator,
    run_windows_private_data_action,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_posix_private_deletion import (
    CodingArchPrivateDataDeletionOwner,
)
from loushang.harness.package_product._coding_posix_private_deletion_journal import (
    CodingArchPrivateDataDeletionJournal,
)
from loushang.harness.package_product._coding_posix_private_expiry import (
    CodingArchPrivateDataBackupExpiryOwner,
    CodingArchPrivateDataBackupExpiryPlanV1,
)
from loushang.harness.package_product._coding_posix_private_restore import (
    CodingArchPrivateDataRestoreOwner,
    CodingArchPrivateDataRestorePlanV1,
)
from loushang.harness.package_product._coding_private_installation import (
    _ARCH_PLUGIN_ID as _PLUGIN_ID,
)
from loushang.harness.package_product._coding_private_installation import (
    coding_arch_workspace_installation_key,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
)

_POLICY_REVISION = "coding-arch-private-data-cli:1"
_EXPIRY_POLICY_REVISION = "coding-arch-backup-expiry-cli:1"
_MAX_INPUT_BYTES = 16 * 1024
_RECORD_INPUT = PrivateDataOperatorProfile(
    label="Coding private-data command",
    maximum_bytes=_MAX_INPUT_BYTES,
    installation_label="Coding Arch",
    restore_plan_type=CodingArchPrivateDataRestorePlanV1,
    expiry_plan_type=CodingArchPrivateDataBackupExpiryPlanV1,
    decode_expiry_confirmation=CodingArchPrivateDataBackupExpiryConfirmationV1.from_dict,
    deletion_policy_revision=_POLICY_REVISION,
    expiry_policy_revision=_EXPIRY_POLICY_REVISION,
    deletion_confirmation_prefix="arch-private-data:",
)
_DELETION_LABEL = "Coding private-data"
_WINDOWS_ACTOR = "local-operator:windows-private-data-cli"


def main(argv: Sequence[str] | None = None) -> int:
    return run_private_data_operator(
        argv,
        product_label="Coding",
        installation_name="Arch",
        plugin_id=_PLUGIN_ID,
        platform=lambda: private_data_operator_platform(os.name, sys.platform),
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        open_posix=open_coding_arch_private_data_backup_client,
        open_windows=lambda workspace, layout: open_coding_windows_arch_backup_candidate_client(
            workspace, layout=layout, runtime_version=version("loushang")
        ),
        run_posix_action=partial(
            run_posix_private_data_action,
            product_label="Coding",
            open_application=lambda layout, workspace: _open_installed_product(
                layout, workspace=workspace,
            ),
            installation_key=lambda layout: coding_arch_workspace_installation_key(layout.scope_id),
            restore_owner=CodingArchPrivateDataRestoreOwner,
            expiry_owner=CodingArchPrivateDataBackupExpiryOwner,
            deletion_owner=CodingArchPrivateDataDeletionOwner,
            deletion_journal=CodingArchPrivateDataDeletionJournal,
            records=_RECORD_INPUT,
            actor_id=lambda: f"local-uid:{os.geteuid()}",
        ),
        run_windows_action=partial(
            run_windows_private_data_action,
            records=_RECORD_INPUT,
            read_confirmation_target=_read_windows_restore_plan,
            actor_id=_WINDOWS_ACTOR,
            label=_DELETION_LABEL,
        ),
    )


_read_windows_restore_plan = _RECORD_INPUT.read_windows_restore_confirmation_target


if __name__ == "__main__":
    raise SystemExit(main())
