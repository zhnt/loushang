"""Keep private-data operations inside their existing Product fences."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from contextlib import AbstractContextManager, closing
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import (
    Any,
    ClassVar,
    Concatenate,
    Generic,
    ParamSpec,
    Protocol,
    TypeVar,
)

from loushang.harness.package_product.application.admission import (
    _SourceLayoutT,
)
from loushang.harness.package_product.application.runtime import (
    FencedOrdinaryProductApplication,
    FencedProductSourceCatalogs,
)
from loushang.harness.package_product.execution.local_wheel import (
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.private_data.custody import (
    WindowsPrivateDataReadProduct,
    _ExpiryReceiptT,
    _PosixPlanT,
    _SdkResultT,
    _SessionLayoutT,
    hold_posix_private_data_product,
    hold_windows_private_data_product,
    hold_windows_private_data_read_product,
    require_private_data_sdk_route,
)
from loushang.harness.package_product.private_data.posix.owners import (
    PosixPrivateDataReadCustody,
    PosixProductBackupExpiryOwner,
    PosixProductBackupOwner,
    PosixProductBackupReadSource,
    PosixProductRestoreOwner,
)
from loushang.harness.package_product.private_data.topology import (
    ProductBackupTopology,
)
from loushang.harness.package_product.private_data.windows.owners import (
    WindowsProductBackupExpiryOwner,
    WindowsProductDeletionConfirmation,
    WindowsProductDeletionOwner,
    WindowsProductRestoreOwner,
    _RestoreConfirmationCo,
    _WindowsRestoreConfirmationReader,
)
from loushang.harness.plugin_management._private_data_expiry import (
    _ConfirmationT,
)
from loushang.harness.plugin_management._private_data_records import (
    PrivateDataRestorePlanWire,
)
from loushang.harness.plugin_management._private_data_restore_windows import (
    _RestorePlan,
)
from loushang.harness.plugin_management.application import (
    PluginBackupRetentionRecordV1,
    PluginBackupRetentionSnapshotV1,
)
from loushang.harness.plugin_management.private_data_backup import (
    R,
    _ExpiryPlanT,
    _RestoreConfirmationT,
    _RestoreResultT,
)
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
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.paths import (
    _BoundWorkspaceProductDirectory,
    is_workspace_directory_identity,
)

_PosixReaderT = TypeVar(
    "_PosixReaderT",
    bound=PosixPrivateDataReadCustody[Any, Any, Any, Any, Any, Any, Any],
    covariant=True,
)
_WriteOwnerT = TypeVar("_WriteOwnerT")
_ReadOwnerT = TypeVar("_ReadOwnerT")
_SdkArgs = ParamSpec("_SdkArgs")


@dataclass(frozen=True, slots=True)
class WindowsPrivateDataSdkAccess(Generic[_SourceLayoutT]):
    """Execute offline commands within the appropriate fenced Product authority."""

    layout: _SourceLayoutT
    workspace: Path
    workspace_scope: Callable[[Path], str]
    source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, Any, Any]
    topology: ProductBackupTopology
    fenced_product_exists: Callable[[], bool]
    assert_workspace: Callable[[], None]
    open_application: Callable[[], FencedOrdinaryProductApplication]
    backup_owner: Callable[[_SourceLayoutT, WindowsLocalWheelProductSessionOwner], object]
    require_kind: Callable[[], None]
    label: str

    def _admit(self) -> None:
        require_private_data_sdk_route(
            assert_workspace=self.assert_workspace,
            available=self.fenced_product_exists,
            unavailable=f"{self.label} Product fence is absent",
        )

    def write(
        self,
        construct: Callable[[_SourceLayoutT, WindowsLocalWheelProductSessionOwner], _WriteOwnerT],
        operation: Callable[[_WriteOwnerT], _SdkResultT],
    ) -> _SdkResultT:
        self._admit()
        with hold_windows_private_data_product(
            self.open_application(),
            error=f"{self.label} Product owner changed",
            check_completed=self.assert_workspace,
        ) as product:
            if construct is not self.backup_owner:
                self.backup_owner(self.layout, product)
            return operation(construct(self.layout, product))

    def read(
        self,
        construct: Callable[[_SourceLayoutT, WindowsPrivateDataReadProduct], _ReadOwnerT],
        operation: Callable[[_ReadOwnerT], _SdkResultT],
    ) -> _SdkResultT:
        self._admit()
        with hold_windows_private_data_read_product(
            self.layout, workspace=self.workspace, workspace_scope=self.workspace_scope,
            source_catalogs=self.source_catalogs, topology=self.topology,
            check_completed=self.assert_workspace,
        ) as product:
            self.require_kind()
            return operation(construct(self.layout, product))


_BackupReceiptCo = TypeVar("_BackupReceiptCo", covariant=True)
_SdkRestorePlanT = TypeVar("_SdkRestorePlanT", bound=PrivateDataRestorePlanWire)
_RestorePreviewPlanT = TypeVar("_RestorePreviewPlanT", bound=_RestorePlan)
_ExpiryPreviewPlanCo = TypeVar("_ExpiryPreviewPlanCo", covariant=True)
_SdkExpiryReceiptT = TypeVar("_SdkExpiryReceiptT")


class _WindowsBackupSdkOwner(Protocol[_BackupReceiptCo]):
    def retain(self, key: PluginInstallationKeyV1) -> _BackupReceiptCo: ...

    def verify(self, key: PluginInstallationKeyV1, backup_id: str) -> _BackupReceiptCo: ...

    def snapshot(self) -> PluginBackupRetentionSnapshotV1: ...


class _WindowsRestoreSdkPreview(
    _WindowsRestoreConfirmationReader[_RestorePreviewPlanT, _RestoreConfirmationCo],
    Protocol[_RestorePreviewPlanT, _RestoreConfirmationCo],
):
    def preview(self, key: PluginInstallationKeyV1, backup_id: str) -> _RestorePreviewPlanT: ...


class _WindowsExpirySdkPreview(Protocol[_ExpiryPreviewPlanCo]):
    def preview(
        self, key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str,
    ) -> _ExpiryPreviewPlanCo: ...


class WindowsPrivateDataSdkOperations(
    _BoundWorkspaceProductDirectory[_SourceLayoutT],
    Generic[
        _SourceLayoutT, _BackupReceiptCo, _SdkRestorePlanT, _RestoreConfirmationT,
        _RestoreResultT, _ExpiryPlanT, _ConfirmationT, _SdkExpiryReceiptT,
    ],
):
    """Run one Installation's offline SDK commands through the fenced Product owners."""

    __slots__ = ()

    runtime_version: str
    runtime_protocol_epoch: int
    _translate_workspace_os_errors = False
    _label: ClassVar[str]
    _deletion_owner_id: ClassVar[str]
    _layout_type: type[_SourceLayoutT]
    _resolve_layout: Callable[[Path], _SourceLayoutT]
    _installation_key_for_scope: Callable[[str], PluginInstallationKeyV1]
    _workspace_scope: Callable[[Path], str]
    _source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, Any, Any]
    _backup_topology: ClassVar[ProductBackupTopology]
    _fenced_product_exists: Callable[[_SourceLayoutT], bool]
    _open_application: Callable[..., FencedOrdinaryProductApplication]
    _require_backup_kind: Callable[[], None]
    _backup_owner: Callable[
        [_SourceLayoutT, WindowsLocalWheelProductSessionOwner], _WindowsBackupSdkOwner[_BackupReceiptCo],
    ]
    _deletion_confirmation_owner: type[WindowsProductDeletionConfirmation[_SourceLayoutT, Any]]
    _deletion_owner: type[WindowsProductDeletionOwner[_SourceLayoutT, Any, Any]]
    _restore_plan_type: type[_SdkRestorePlanT]
    _restore_owner: type[
        WindowsProductRestoreOwner[_SourceLayoutT, _SdkRestorePlanT, _RestoreConfirmationT, _RestoreResultT]
    ]
    _restore_preview_owner: Callable[
        [_SourceLayoutT, WindowsPrivateDataReadProduct], _WindowsRestoreSdkPreview[_SdkRestorePlanT, _RestoreConfirmationT],
    ]
    _expiry_plan_type: type[_ExpiryPlanT]
    _expiry_owner: type[
        WindowsProductBackupExpiryOwner[_SourceLayoutT, _ExpiryPlanT, _ConfirmationT, _SdkExpiryReceiptT]
    ]
    _expiry_preview_owner: Callable[
        [_SourceLayoutT, WindowsPrivateDataReadProduct], _WindowsExpirySdkPreview[_ExpiryPlanT],
    ]

    def __post_init__(self) -> None:
        workspace, layout = self.workspace, self.layout
        if (
            os.name != "nt"
            or not isinstance(layout, self._layout_type)
            or layout.scope_id != self._resolve_layout(workspace).scope_id
            or not workspace.is_absolute()
            or workspace != workspace.resolve(strict=True)
            or type(self.runtime_version) is not str
            or not self.runtime_version
            or type(self.runtime_protocol_epoch) is not int
            or self.runtime_protocol_epoch < 1
        ):
            raise ValueError(f"{self._label} backup candidate is unavailable")
        self._assert_workspace_identity()

    @property
    def installation_key(self) -> PluginInstallationKeyV1:
        return self._installation_key_for_scope(self.layout.scope_id)

    def _access(self) -> WindowsPrivateDataSdkAccess[_SourceLayoutT]:
        return WindowsPrivateDataSdkAccess(
            layout=self.layout, workspace=self.workspace, workspace_scope=self._workspace_scope,
            source_catalogs=self._source_catalogs, topology=self._backup_topology,
            fenced_product_exists=lambda: self._fenced_product_exists(self.layout),
            assert_workspace=self._assert_workspace_identity,
            open_application=lambda: self._open_application(
                self.layout, workspace=self.workspace, runtime_version=self.runtime_version,
                runtime_protocol_epoch=self.runtime_protocol_epoch, windows_candidate=True,
            ),
            backup_owner=self._backup_owner,
            require_kind=self._require_backup_kind,
            label=f"{self._label} backup",
        )

    def retain(self) -> _BackupReceiptCo:
        """Retain the current exact source under the Product offline gate."""

        return self._access().write(
            self._backup_owner,
            lambda owner: owner.retain(self.installation_key),
        )

    def verify(self, backup_id: str) -> _BackupReceiptCo:
        """Reopen and verify one exact archive, even if source bytes are absent."""

        return self._access().write(
            self._backup_owner,
            lambda owner: owner.verify(self.installation_key, backup_id),
        )

    def status(self) -> PluginBackupRetentionRecordV1:
        """Read the conservative Product backup projection."""

        return self._access().write(
            self._backup_owner,
            lambda owner: owner.snapshot().require_only_installation(
                self.installation_key, foreign=f"{self._label} backup status changed",
            ),
        )

    def deletion_preview(self) -> PluginPrivateDataDeletionPlanV1:
        """Read one exact Installation deletion target through the fenced Product."""

        return self._access().write(
            self._deletion_confirmation_owner,
            lambda owner: owner.plan_for(self.installation_key),
        )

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
        return self._access().write(
            self._deletion_confirmation_owner,
            lambda owner: owner.record_confirmation(
                plan, confirmation, actor_id=actor_id, policy_revision=policy_revision,
            ),
        )

    def delete_confirmed(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1:
        """Resume or finish only the separately confirmed removed Installation."""

        self._require_deletion_command(plan, confirmation)
        return self._access().write(
            self._deletion_owner,
            lambda owner: owner.delete_confirmed(plan, confirmation),
        )

    def restore_preview(self, backup_id: str) -> _SdkRestorePlanT:
        """Reopen Product and verify deletion, archive, and absent target."""

        return self._access().read(
            self._restore_preview_owner,
            lambda owner: owner.preview(self.installation_key, backup_id),
        )

    def restore(self, plan: _SdkRestorePlanT) -> _RestoreResultT:
        """Write only the exact offline backup selected by a prior preview."""

        self._require_restore_plan(plan)
        return self._access().write(
            self._restore_owner,
            lambda owner: owner.restore(plan),
        )

    def restore_confirm(self, plan: _SdkRestorePlanT) -> _RestoreConfirmationT:
        """Independently confirm completed restore and current exact bytes."""

        self._require_restore_plan(plan)
        return self._access().write(
            self._restore_owner,
            lambda owner: owner.confirm(plan),
        )

    def restore_confirm_verify(
        self, plan: _SdkRestorePlanT, confirmation_id: str
    ) -> _RestoreConfirmationT:
        self._require_restore_plan(plan)
        return self._access().read(
            self._restore_preview_owner,
            lambda owner: owner.verify_confirmation(plan, confirmation_id),
        )

    def backup_expiry_preview(
        self, backup_id: str, confirmation_id: str
    ) -> _ExpiryPlanT:
        """Read the exact archive and independent restore confirmation."""

        return self._access().read(
            self._expiry_preview_owner,
            lambda owner: owner.preview(self.installation_key, backup_id, confirmation_id),
        )

    def backup_expiry_confirm(
        self,
        plan: _ExpiryPlanT,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> _ConfirmationT:
        """Record separate operator acceptance of the exact current archive."""

        self._expiry_plan_type.require_installation(plan, self.installation_key, label=self._label)
        return self._access().write(
            self._expiry_owner,
            lambda owner: owner.confirm(plan, actor_id=actor_id, policy_revision=policy_revision),
        )

    def backup_expire(
        self,
        plan: _ExpiryPlanT,
        confirmation: _ConfirmationT,
    ) -> _SdkExpiryReceiptT:
        """Resume or complete one independently confirmed archive expiry."""

        self._expiry_plan_type.require_installation(plan, self.installation_key, label=self._label)
        return self._access().write(
            self._expiry_owner,
            lambda owner: owner.expire(plan, confirmation),
        )

    def _require_deletion_command(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> None:
        require_confirmed_deletion_command(
            plan,
            confirmation,
            owner_id=self._deletion_owner_id,
            invalid=f"{self._label} deletion command is foreign",
            expected_installation=lambda: self.installation_key,
        )

    def _require_restore_plan(self, plan: _SdkRestorePlanT) -> None:
        self._restore_plan_type._require_binding(
            plan, key=lambda: self.installation_key, require_absent=True,
            invalid=f"{self._label} restore plan is foreign",
        )


@dataclass(frozen=True, slots=True)
class PosixPrivateDataSdkAccess(Generic[_PosixReaderT]):
    """Run an offline SDK operation inside its admitted Product scope."""

    fenced_product_exists: Callable[[], bool]
    open_reader: Callable[[], _PosixReaderT]
    open_application: Callable[[], FencedOrdinaryProductApplication]
    assert_workspace: Callable[[], None]
    label: str
    installation_key: Callable[[], PluginInstallationKeyV1]

    def _admit(self) -> None:
        require_private_data_sdk_route(
            assert_workspace=self.assert_workspace,
            available=lambda: (
                os.name == "posix" and sys.platform.startswith("linux")
                and self.fenced_product_exists()
            ),
            unavailable=f"{self.label} Product route is unavailable",
        )

    def write(
        self, operation: Callable[[PosixLocalWheelProductSessionOwner], _SdkResultT]
    ) -> _SdkResultT:
        self._admit()
        with hold_posix_private_data_product(
            self.open_application(),
            error=f"{self.label} Product owner is unsupported",
            check_opened=self.assert_workspace,
            cleanup_note=f"{self.label} Product cleanup also failed",
        ) as product:
            return operation(product)

    def read_installation(
        self,
        bind_operation: Callable[
            [_PosixReaderT], Callable[Concatenate[PluginInstallationKeyV1, _SdkArgs], _SdkResultT]
        ],
        /,
        *args: _SdkArgs.args,
        **kwargs: _SdkArgs.kwargs,
    ) -> _SdkResultT:
        """Resolve the Installation inside the original offline reader scope."""
        self._admit()
        with closing(self.open_reader()) as reader:
            try:
                return bind_operation(reader)(self.installation_key(), *args, **kwargs)
            finally:
                self.assert_workspace()

    def write_installation(
        self,
        open_owner: Callable[[PosixLocalWheelProductSessionOwner], _WriteOwnerT],
        bind_operation: Callable[
            [_WriteOwnerT], Callable[Concatenate[PluginInstallationKeyV1, _SdkArgs], _SdkResultT]
        ],
        /,
        *args: _SdkArgs.args,
        **kwargs: _SdkArgs.kwargs,
    ) -> _SdkResultT:
        """Open the operation owner and bind the Installation under Product custody."""
        return self.write(
            lambda product: bind_operation(open_owner(product))(self.installation_key(), *args, **kwargs)
        )

    def backup_status(
        self, open_retention: Callable[[], AbstractContextManager[PluginBackupRetentionSnapshotV1]],
        *, foreign: str,
    ) -> PluginBackupRetentionRecordV1:
        self._admit()
        with open_retention() as snapshot:
            return snapshot.require_only_installation(self.installation_key(), foreign=foreign)


class PosixPrivateDataSdkOperations(
    _BoundWorkspaceProductDirectory[_SessionLayoutT],
    Generic[_SessionLayoutT, R, _PosixPlanT, _RestoreConfirmationT, _RestoreResultT, _ExpiryPlanT, _ConfirmationT, _ExpiryReceiptT],
):
    """Execute one Installation's SDK commands through the existing POSIX owners."""

    __slots__ = ()

    _installation_label: ClassVar[str]
    _expiry_policy_revision: ClassVar[str]
    _installation_key_for_scope: Callable[[str], PluginInstallationKeyV1]
    _matches_layout: Callable[[Path, _SessionLayoutT], bool]
    _fenced_product_exists: Callable[[_SessionLayoutT], bool]
    _open_application: Callable[..., FencedOrdinaryProductApplication]
    _open_reader: Callable[
        ..., PosixPrivateDataReadCustody[_SessionLayoutT, Any, R, Any, _RestoreConfirmationT, _PosixPlanT, _ExpiryPlanT]
    ]
    _backup_read_source: type[PosixProductBackupReadSource[_SessionLayoutT, Any, Any]]
    _backup_owner: Callable[
        [_SessionLayoutT, PosixLocalWheelProductSessionOwner],
        PosixProductBackupOwner[_SessionLayoutT, Any, R],
    ]
    _restore_plan_type: type[_PosixPlanT]
    _restore_owner: Callable[
        [_SessionLayoutT, PosixLocalWheelProductSessionOwner],
        PosixProductRestoreOwner[_SessionLayoutT, Any, R, Any, _RestoreConfirmationT, _PosixPlanT, _RestoreResultT],
    ]
    _expiry_plan_type: type[_ExpiryPlanT]
    _expiry_owner: Callable[
        [_SessionLayoutT, PosixLocalWheelProductSessionOwner],
        PosixProductBackupExpiryOwner[
            _SessionLayoutT, Any, R, Any, _RestoreConfirmationT,
            _ExpiryPlanT, _ConfirmationT, Any, _ExpiryReceiptT,
        ],
    ]

    def __post_init__(self) -> None:
        if (
            not self._matches_layout(self.workspace, self.layout)
            or not is_workspace_directory_identity(self.workspace_identity)
        ):
            raise ValueError(f"{self._installation_label} backup workspace is invalid")

    @property
    def installation_key(self) -> PluginInstallationKeyV1:
        return self._installation_key_for_scope(self.layout.scope_id)

    def _access(self) -> PosixPrivateDataSdkAccess[
        PosixPrivateDataReadCustody[_SessionLayoutT, Any, R, Any, _RestoreConfirmationT, _PosixPlanT, _ExpiryPlanT]
    ]:
        return PosixPrivateDataSdkAccess(
            fenced_product_exists=partial(self._fenced_product_exists, self.layout),
            open_reader=partial(
                self._open_reader, layout=self.layout, workspace=self.workspace,
                workspace_identity=self.workspace_identity,
            ),
            open_application=partial(self._open_application, self.layout, workspace=self.workspace),
            assert_workspace=self._assert_workspace_identity,
            label=f"{self._installation_label} backup",
            installation_key=lambda: self.installation_key,
        )

    @staticmethod
    def _expiry_actor() -> str:
        return f"local-uid:{os.geteuid()}"

    def retain(self) -> R:
        """Retain or replay the archive for the current exact source snapshot."""

        return self._access().write_installation(
            partial(self._backup_owner, self.layout),
            lambda owner: owner.retain,
        )

    def verify(self, backup_id: str) -> R:
        """Reopen and verify one retained archive by its exact digest."""

        return self._access().read_installation(lambda reader: reader.verify_backup, backup_id)

    def deletion_preview(self) -> PluginPrivateDataDeletionPlanV1:
        return self._access().read_installation(lambda reader: reader.deletion_preview)

    def restore_preview(self, backup_id: str) -> _PosixPlanT:
        """Read a removed Installation's exact restore plan."""

        return self._access().read_installation(
            lambda reader: reader.restore_preview, backup_id,
        )

    def restore(self, plan: _PosixPlanT) -> _RestoreResultT:
        """Apply one explicitly supplied plan under the offline Product fence."""

        self._restore_plan_type._require_binding(
            plan, key=lambda: self.installation_key,
        )
        return self._access().write_installation(
            partial(self._restore_owner, self.layout),
            lambda owner: lambda key: owner.restore(key, plan.backup_id, expected_plan=plan),
        )

    def confirm_restore(self, backup_id: str) -> _RestoreConfirmationT:
        """Verify a completed restore and record its exact confirmation."""

        return self._access().write_installation(
            partial(self._restore_owner, self.layout),
            lambda owner: owner.confirm, backup_id,
        )

    def verify_restore_confirmation(
        self, backup_id: str, confirmation_id: str
    ) -> _RestoreConfirmationT:
        """Reopen a confirmation against current restored and archive bytes."""

        return self._access().read_installation(
            lambda reader: reader.verify_restore_confirmation, backup_id, confirmation_id,
        )

    def expiry_preview(
        self, backup_id: str, restore_confirmation_id: str
    ) -> _ExpiryPlanT:
        """Read the exact archive-expiry plan after a confirmed restore."""

        return self._access().read_installation(
            lambda reader: reader.expiry_preview, backup_id, restore_confirmation_id,
        )

    backup_expiry_preview = expiry_preview

    def confirm_expiry(self, plan: _ExpiryPlanT) -> _ConfirmationT:
        """Record a separate local-operator acceptance of one current plan."""

        self._expiry_plan_type.require_installation(plan, self.installation_key, label=self._installation_label)
        return self._access().write(
            lambda product: self._expiry_owner(self.layout, product).confirm(
                plan,
                actor_id=self._expiry_actor(),
                policy_revision=self._expiry_policy_revision,
            ),
        )

    def expire(
        self,
        plan: _ExpiryPlanT,
        confirmation: _ConfirmationT,
    ) -> _ExpiryReceiptT:
        """Expire only one independently confirmed archive with durable replay."""

        self._expiry_plan_type.require_installation(plan, self.installation_key, label=self._installation_label)
        return self._access().write(
            lambda product: self._expiry_owner(self.layout, product).expire(plan, confirmation),
        )

    def status(self) -> PluginBackupRetentionRecordV1:
        """Read the backup owner's typed status without changing retention."""

        return self._access().backup_status(
            partial(
                self._backup_read_source.hold_snapshot, self.layout,
                assert_workspace=self._assert_workspace_identity,
            ),
            foreign=f"{self._installation_label} backup status changed Installation",
        )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._private_data_custody"
)
