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
    PrivateDataOperatorProfile,
    run_posix_private_data_action,
    run_private_data_operator,
    run_windows_private_data_action,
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
    return run_posix_private_data_action(
        args,
        product_label="Coding",
        open_application=partial(_open_installed_product, layout, workspace=workspace),
        installation_key=lambda: coding_arch_workspace_installation_key(layout.scope_id),
        restore_owner=partial(CodingArchPrivateDataRestoreOwner, layout),
        expiry_owner=partial(CodingArchPrivateDataBackupExpiryOwner, layout),
        deletion_owner=partial(CodingArchPrivateDataDeletionOwner, layout),
        deletion_journal=CodingArchPrivateDataDeletionJournal,
        records=_RECORD_INPUT,
        actor_id=lambda: f"local-uid:{os.geteuid()}",
    )


def _run_windows_action(
    client: CodingWindowsArchBackupCandidateClientV1,
    args: argparse.Namespace,
) -> dict[str, object]:
    return run_windows_private_data_action(
        client, args,
        records=_RECORD_INPUT,
        read_confirmation_target=_read_windows_restore_plan,
        actor_id=_WINDOWS_ACTOR,
        label=_DELETION_LABEL,
    )


_read_windows_restore_plan = _RECORD_INPUT.read_windows_restore_confirmation_target


if __name__ == "__main__":
    raise SystemExit(main())
