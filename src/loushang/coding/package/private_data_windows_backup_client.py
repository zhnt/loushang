"""Explicit, offline Windows candidate client for Coding Arch private data.

This entry point does not select the ordinary Windows management route. It
reopens the fenced Product for each operation. Deletion requires a separately
recorded confirmation; restore requires the exact preview plan. All writes
remain candidates until native Windows proof is accepted.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import TypeVar

from loushang.coding.package.epoch_layout import (
    coding_fenced_product_exists,
)
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    _workspace_scope_id,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._private_data_custody import (
    _WindowsPrivateDataProduct,
    hold_private_data_product,
    hold_windows_private_data_read_product,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.application import PluginBackupRetentionRecordV1
from loushang.harness.plugin_management.private_data_confirmation import (
    PluginPrivateDataConfirmationRecordV1,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
    PluginPrivateDataDeletionReceiptV1,
    require_confirmed_deletion_command,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.workspace.paths import (
    read_workspace_directory_identity,
    resolve_workspace_directory_identity,
)

from .installation_private_data import coding_arch_workspace_installation_key
from .private_data_backup_expiry_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
    require_expiry_plan_installation,
)
from .private_data_backup_records import CodingArchPrivateDataBackupReceiptV1
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_records import (
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)
from .private_data_windows_backup import CodingWindowsArchPrivateDataBackupOwner
from .private_data_windows_backup_expiry_owner import (
    CodingWindowsArchPrivateDataBackupExpiryOwner,
)
from .private_data_windows_backup_expiry_preview import (
    CodingWindowsArchPrivateDataBackupExpiryPreview,
)
from .private_data_windows_confirmation import (
    _OWNER_ID,
    CodingWindowsArchPrivateDataConfirmationOwner,
)
from .private_data_windows_deletion_owner import (
    CodingWindowsArchPrivateDataDeletionOwner,
)
from .private_data_windows_restore_owner import CodingWindowsArchPrivateDataRestoreOwner
from .private_data_windows_restore_preview import (
    CodingWindowsArchPrivateDataRestorePreview,
)
from .product_backup_types import _TOPOLOGY, _require_arch_backup_kind
from .product_runtime import (
    _SOURCE_CATALOGS,
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    open_coding_fenced_product_application_owner,
)

_OwnerT = TypeVar("_OwnerT")


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupCandidateClientV1:
    workspace: Path
    layout: CodingPluginLifecycleStateLayout
    workspace_identity: tuple[int, int]
    runtime_version: str
    runtime_protocol_epoch: int

    def __post_init__(self) -> None:
        if (
            os.name != "nt"
            or not isinstance(self.layout, CodingPluginLifecycleStateLayout)
            or self.layout.scope_id
            != resolve_coding_plugin_lifecycle_state_layout(self.workspace).scope_id
            or not self.workspace.is_absolute()
            or self.workspace != self.workspace.resolve(strict=True)
            or type(self.runtime_version) is not str
            or not self.runtime_version
            or type(self.runtime_protocol_epoch) is not int
            or self.runtime_protocol_epoch < 1
        ):
            raise ValueError("Windows Coding Arch backup candidate is unavailable")
        self._assert_workspace_identity()

    @property
    def installation_key(self) -> PluginInstallationKeyV1:
        return coding_arch_workspace_installation_key(self.layout.scope_id)

    def retain(self) -> CodingArchPrivateDataBackupReceiptV1:
        """Retain the current exact source under the Product offline gate."""

        with self._owner(CodingWindowsArchPrivateDataBackupOwner) as owner:
            return owner.retain(self.installation_key)

    def verify(self, backup_id: str) -> CodingArchPrivateDataBackupReceiptV1:
        """Reopen and verify one exact archive, even if source bytes are absent."""

        with self._owner(CodingWindowsArchPrivateDataBackupOwner) as owner:
            return owner.verify(self.installation_key, backup_id)

    def status(self) -> PluginBackupRetentionRecordV1:
        """Read the conservative Product backup projection."""

        with self._owner(CodingWindowsArchPrivateDataBackupOwner) as owner:
            return owner.snapshot().require_only_installation(
                self.installation_key, foreign="Windows Coding Arch backup status changed"
            )

    def deletion_preview(self) -> PluginPrivateDataDeletionPlanV1:
        """Read one exact Arch deletion target through the fenced Product."""

        with self._owner(CodingWindowsArchPrivateDataConfirmationOwner) as owner:
            return owner.plan_for(self.installation_key)

    def deletion_confirm(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> PluginPrivateDataConfirmationRecordV1:
        """Record separate operator acceptance of an unchanged target."""

        self._require_deletion_command(plan, confirmation)
        with self._owner(CodingWindowsArchPrivateDataConfirmationOwner) as owner:
            return owner.record_confirmation(
                plan,
                confirmation,
                actor_id=actor_id,
                policy_revision=policy_revision,
            )

    def delete_confirmed(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1:
        """Resume or finish only the separately confirmed removed Installation."""

        self._require_deletion_command(plan, confirmation)
        with self._owner(CodingWindowsArchPrivateDataDeletionOwner) as owner:
            return owner.delete_confirmed(plan, confirmation)

    def restore_preview(self, backup_id: str) -> CodingArchPrivateDataRestorePlanV1:
        """Reopen Product and verify deletion, archive, and absent target."""

        with self._read_owner(CodingWindowsArchPrivateDataRestorePreview) as owner:
            return owner.preview(self.installation_key, backup_id)

    def restore(
        self, plan: CodingArchPrivateDataRestorePlanV1
    ) -> CodingArchPrivateDataRestoreResultV1:
        """Write only the exact offline backup selected by a prior preview."""

        self._require_restore_plan(plan)
        with self._owner(CodingWindowsArchPrivateDataRestoreOwner) as owner:
            return owner.restore(plan)

    def restore_confirm(
        self, plan: CodingArchPrivateDataRestorePlanV1
    ) -> CodingArchPrivateDataRestoreConfirmationV1:
        """Independently confirm completed restore and current exact bytes."""

        self._require_restore_plan(plan)
        with self._owner(CodingWindowsArchPrivateDataRestoreOwner) as owner:
            return owner.confirm(plan)

    def restore_confirm_verify(
        self, plan: CodingArchPrivateDataRestorePlanV1, confirmation_id: str
    ) -> CodingArchPrivateDataRestoreConfirmationV1:
        self._require_restore_plan(plan)
        with self._read_owner(CodingWindowsArchPrivateDataRestorePreview) as owner:
            return owner.verify_confirmation(plan, confirmation_id)

    def backup_expiry_preview(
        self, backup_id: str, confirmation_id: str
    ) -> CodingArchPrivateDataBackupExpiryPlanV1:
        """Read the exact archive and independent restore confirmation."""

        with self._read_owner(CodingWindowsArchPrivateDataBackupExpiryPreview) as owner:
            return owner.preview(self.installation_key, backup_id, confirmation_id)

    def backup_expiry_confirm(
        self,
        plan: CodingArchPrivateDataBackupExpiryPlanV1,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> CodingArchPrivateDataBackupExpiryConfirmationV1:
        """Record separate operator acceptance of the exact current archive."""

        require_expiry_plan_installation(plan, self.installation_key, label="Windows Coding Arch")
        with self._owner(CodingWindowsArchPrivateDataBackupExpiryOwner) as owner:
            return owner.confirm(plan, actor_id=actor_id, policy_revision=policy_revision)

    def backup_expire(
        self,
        plan: CodingArchPrivateDataBackupExpiryPlanV1,
        confirmation: CodingArchPrivateDataBackupExpiryConfirmationV1,
    ) -> CodingArchPrivateDataBackupExpiryReceiptV1:
        """Resume or complete one independently confirmed archive expiry."""

        require_expiry_plan_installation(plan, self.installation_key, label="Windows Coding Arch")
        with self._owner(CodingWindowsArchPrivateDataBackupExpiryOwner) as owner:
            return owner.expire(plan, confirmation)

    def _require_deletion_command(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> None:
        require_confirmed_deletion_command(
            plan,
            confirmation,
            owner_id=_OWNER_ID,
            invalid="Windows Coding Arch deletion command is foreign",
            expected_installation=lambda: self.installation_key,
        )

    def _require_restore_plan(self, plan: CodingArchPrivateDataRestorePlanV1) -> None:
        CodingArchPrivateDataRestorePlanV1._require_binding(
            plan, key=lambda: self.installation_key, require_absent=True,
            invalid="Windows Coding Arch restore plan is foreign",
        )

    @contextmanager
    def _owner(
        self,
        construct: Callable[
            [CodingPluginLifecycleStateLayout, WindowsLocalWheelProductSessionOwner], _OwnerT
        ],
    ) -> Iterator[_OwnerT]:
        self._require_fenced_workspace()
        application = open_coding_fenced_product_application_owner(
            self.layout,
            workspace=self.workspace,
            runtime_version=self.runtime_version,
            runtime_protocol_epoch=self.runtime_protocol_epoch,
            windows_candidate=True,
        )
        with hold_private_data_product(
            application,
            WindowsLocalWheelProductSessionOwner,
            PackageProductWindowsFencedRuntimeOwner,
            error="Windows Coding Arch backup Product owner changed",
        ) as product:
            if construct is not CodingWindowsArchPrivateDataBackupOwner:
                # All candidate commands still enter through the original backup authority.
                CodingWindowsArchPrivateDataBackupOwner(self.layout, product)
            yield construct(self.layout, product)
            self._assert_workspace_identity()

    @contextmanager
    def _read_owner(
        self,
        construct: Callable[[CodingPluginLifecycleStateLayout, _WindowsPrivateDataProduct], _OwnerT],
    ) -> Iterator[_OwnerT]:
        self._require_fenced_workspace()
        if _workspace_scope_id(self.layout.historical_origin or self.workspace) != self.layout.scope_id:
            raise ValueError("Coding Product workspace scope changed")
        with hold_windows_private_data_read_product(
            self.layout, workspace=self.workspace, source_catalogs=_SOURCE_CATALOGS, topology=_TOPOLOGY,
        ) as product:
            _require_arch_backup_kind()
            yield construct(self.layout, product)
            self._assert_workspace_identity()

    def _require_fenced_workspace(self) -> None:
        self._assert_workspace_identity()
        if not coding_fenced_product_exists(self.layout):
            raise ValueError("Windows Coding Arch backup Product fence is absent")

    def _assert_workspace_identity(self) -> None:
        identity = read_workspace_directory_identity(self.workspace)
        if (
            identity is None
            or self.workspace.resolve(strict=True) != self.workspace
            or identity != self.workspace_identity
        ):
            raise ValueError("Windows Coding Arch backup workspace changed")


def open_coding_windows_arch_backup_candidate_client(
    workspace: str | Path,
    *,
    layout: CodingPluginLifecycleStateLayout | None = None,
    runtime_version: str | None = None,
    runtime_protocol_epoch: int = CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
) -> CodingWindowsArchBackupCandidateClientV1:
    root, identity = resolve_workspace_directory_identity(
        workspace, unavailable=lambda: ValueError("Windows Coding Arch backup workspace is unavailable")
    )
    return CodingWindowsArchBackupCandidateClientV1(
        workspace=root,
        layout=layout or resolve_coding_plugin_lifecycle_state_layout(root),
        workspace_identity=identity,
        runtime_version=runtime_version or version("loushang"),
        runtime_protocol_epoch=runtime_protocol_epoch,
    )


__all__ = [
    "CodingWindowsArchBackupCandidateClientV1",
    "open_coding_windows_arch_backup_candidate_client",
]
