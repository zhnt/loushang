"""Restore plans, confirmation and POSIX publication from verified archives."""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, Literal, Protocol, TypeVar

from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.plugin_management.private_data.deletion import (
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionReceiptV1,
    PrivateDataDeletionTarget,
)
from loushang.harness.plugin_management.private_data.expiry import (
    ExpiryPlan,
    matches_expiry_archive,
    plan_verified_backup_expiry,
    require_expiry_restore_history,
)
from loushang.harness.plugin_management.private_data.records import (
    _valid_digest,
)
from loushang.harness.plugin_management.private_data.restore_journal import (
    PrivateDataRestoreConfirmation,
    PrivateDataRestoreConfirmationJournal,
    PrivateDataRestoreEvent,
    PrivateDataRestoreJournal,
)
from loushang.harness.plugin_management.state.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.resources.packages._file_consumption import closing_descriptor
from loushang.harness.resources.packages._private_tree_posix import (
    PrivatePosixTreeIO,
    metadata_identity,
)
from loushang.harness.sdk_surface import _restore_module_identities

from .archive import (
    PrivateArchiveCodec,
    PrivateTreePreparePort,
    R,
    _read_deleted_archive,
    inspect_private_expiry_archive,
    verify_posix_restored_target,
    verify_private_archive,
)


class PrivateDataRestorePlan(Protocol):
    @property
    def deletion_receipt_id(self) -> str: ...
    @property
    def source_target_id(self) -> str: ...
    @property
    def desired_inventory_revision(self) -> int: ...
    @property
    def target_state(self) -> Literal["absent", "same_bytes"]: ...


class _RestoreDeletionHistory(Protocol):
    def current_start(self) -> object | None: ...

    def events(self) -> Sequence[PluginPrivateDataDeletionEventV1[PrivateDataDeletionTarget]]: ...


_RestorePlanT = TypeVar("_RestorePlanT")
_RestoreConfirmationT = TypeVar("_RestoreConfirmationT", bound=PrivateDataRestoreConfirmation)
_RestoreEventT = TypeVar("_RestoreEventT", bound=PrivateDataRestoreEvent)
_RestoreResultT = TypeVar("_RestoreResultT")
_RestoreSourceT = TypeVar("_RestoreSourceT", bound=PrivateDataDeletionTarget)


_ExpiryPlanT = TypeVar("_ExpiryPlanT", bound=ExpiryPlan)


def preview_posix_backup_expiry(
    key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str,
    *, offline: Callable[[], AbstractContextManager[None]],
    restores: Callable[[], PosixPrivateDataRestore[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT]],
    create_plan: type[_ExpiryPlanT],
) -> _ExpiryPlanT:
    """Read one expiry plan using the caller's existing offline authority."""
    if not _valid_digest(backup_id):
        raise ValueError(f"{create_plan._label} backup expiry ID is invalid")
    with offline():
        return restores().preview_expiry(key, backup_id, confirmation_id, create_plan=create_plan)


@dataclass(frozen=True, slots=True)
class PosixPrivateDataRestore(
    Generic[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT]
):
    """Verify and restore a Product-admitted archive under its offline fence."""

    private_base: Path
    io: PrivatePosixTreeIO
    codec: PrivateArchiveCodec[_RestoreSourceT, R]
    backup_parent: Callable[[PluginInstallationKeyV1], Path]
    capture_target: Callable[[Path], _RestoreSourceT]
    stage_prefix: str
    stage_suffix: str

    desired_snapshot: Callable[[], PluginDesiredStateSnapshotV1]
    deletion_journal: Callable[[], _RestoreDeletionHistory]
    restore_journal: Callable[[], PrivateDataRestoreJournal[_RestoreEventT]]
    confirmation_journal: Callable[
        [], PrivateDataRestoreConfirmationJournal[_RestoreConfirmationT]
    ]
    create_confirmation: Callable[..., _RestoreConfirmationT]
    identity_for: Callable[[PluginInstallationKeyV1, str, str], str]
    resolve_target: Callable[[PluginInstallationKeyV1], Path]

    def _admit(
        self,
        key: PluginInstallationKeyV1,
        *,
        removal_error: str,
        expected_plan: PrivateDataRestorePlan | None = None,
    ) -> tuple[PluginDesiredStateSnapshotV1, _RestoreDeletionHistory]:
        desired = self.desired_snapshot()
        if desired.installation(key).selection.desired_state != "absent":
            raise ValueError(removal_error)
        if (
            expected_plan is not None
            and desired.inventory_revision != expected_plan.desired_inventory_revision
        ):
            raise ValueError(f"{self.io.label} restore Desired revision changed")
        deletion = self.deletion_journal()
        if deletion.current_start() is not None:
            raise ValueError(f"{self.io.label} deletion is unfinished")
        return desired, deletion

    def _source(
        self,
        name: str,
        key: PluginInstallationKeyV1,
        deletion_events: Callable[
            [], Sequence[PluginPrivateDataDeletionEventV1[PrivateDataDeletionTarget]]
        ],
        *,
        installation_error: str,
        deletion_error: str,
    ) -> tuple[_RestoreSourceT, PluginPrivateDataDeletionReceiptV1]:
        parent = self.backup_parent(key)
        with closing_descriptor(
            self.io.open_path(self.private_base, parent)
        ) as parent_fd:
            receipt, source, deletion = _read_deleted_archive(
                parent_fd,
                name,
                key,
                io=self.io,
                codec=self.codec,
                deletion_events=deletion_events,
                installation_error=installation_error,
                deletion_error=deletion_error,
            )
            verify_private_archive(
                parent_fd, name, key, source, receipt, io=self.io, codec=self.codec
            )
        return source, deletion

    def preview(
        self,
        target: Path,
        name: str,
        key: PluginInstallationKeyV1,
        *,
        create_plan: Callable[..., _RestorePlanT],
    ) -> _RestorePlanT:
        label = self.io.label
        desired, deletion = self._admit(
            key, removal_error=f"{label} restore requires a removed Installation"
        )
        source, receipt = self._source(
            name,
            key,
            deletion.events,
            installation_error=f"{label} restore Installation changed",
            deletion_error=f"{label} restore lacks completed deletion",
        )
        target_present = self._observe_restore_target(target, source, name)
        return create_plan(
            installation_key=key,
            backup_id=name,
            deletion_receipt_id=receipt.receipt_id,
            source_target_id=source.target_id,
            desired_inventory_revision=desired.inventory_revision,
            target_state="same_bytes" if target_present else "absent",
        )

    def _observe_restore_target(
        self, target: Path, source: _RestoreSourceT, name: str
    ) -> bool:
        target_present = self.capture_target(target).root_identity is not None
        if target_present:
            verify_posix_restored_target(self.private_base, target, source, io=self.io)
        self.io.require_no_foreign_restore_stage(
            self.private_base,
            target,
            stage_name=self.stage_prefix + name + self.stage_suffix,
            stage_prefix=self.stage_prefix,
            stage_suffix=self.stage_suffix,
            target_present=target_present,
        )
        return target_present

    def preview_expiry(
        self,
        key: PluginInstallationKeyV1,
        backup_id: str,
        confirmation_id: str,
        *,
        create_plan: Callable[..., _ExpiryPlanT],
    ) -> _ExpiryPlanT:
        """Read the completed recovery, its confirmation, and the exact archive."""
        label = self.io.label
        confirmation, completion, target_id = self._confirmed_restore(
            key, backup_id, confirmation_id,
            stale_message=f"{label} backup expiry confirmation is stale",
        )
        desired = self.desired_snapshot()
        if desired.installation(key).selection.desired_state != "absent":
            raise ValueError(f"{label} backup expiry requires removal")
        receipt, source, _identity, archive = inspect_private_expiry_archive(
            self.private_base,
            self.backup_parent(key),
            backup_id,
            key,
            io=self.io,
            codec=self.codec,
            recapture=lambda: self.capture_target(self.backup_parent(key) / backup_id),
            installation_error=f"{label} backup expiry Installation changed",
            changed_error=f"{label} backup expiry archive changed",
        )
        return plan_verified_backup_expiry(
            create_plan,
            source,
            confirmation,
            completion,
            archive,
            key=key,
            backup_id=backup_id,
            backup_receipt_id=receipt.receipt_id,
            restored_target_id=target_id,
            desired_inventory_revision=desired.inventory_revision,
        )

    def require_current_expiry_archive(
        self,
        plan: ExpiryPlan,
    ) -> _RestoreSourceT:
        """Recheck the original archive before the first filesystem effect."""
        key = plan.installation_key
        completion, target_id = self.completed(plan.backup_id, key)
        label = self.io.label
        if (
            completion.record_digest != plan.restore_completion_digest
            or target_id != plan.restored_target_id
        ):
            raise ValueError(f"{label} backup expiry restore changed")
        self.require_expiry_recovery(plan)
        archive = self.capture_target(self.backup_parent(key) / plan.backup_id)
        if not matches_expiry_archive(archive, plan):
            raise ValueError(f"{label} backup expiry archive changed")
        return archive

    def require_expiry_recovery(
        self,
        plan: ExpiryPlan,
    ) -> None:
        """Verify retained history and current restored bytes after archive rename."""
        label, key = self.io.label, plan.installation_key
        desired = self.desired_snapshot()
        if (
            desired.inventory_revision != plan.desired_inventory_revision
            or desired.installation(key).selection.desired_state != "absent"
        ):
            raise ValueError(f"{label} backup expiry Desired State changed")
        require_expiry_restore_history(
            plan,
            confirmations=lambda: self.confirmation_journal().records(),
            restores=lambda: self.restore_journal().events(),
            label=label,
        )
        restored = self.capture_target(self.resolve_target(key))
        if restored.target_id != plan.restored_target_id:
            raise ValueError(f"{label} backup expiry restored data changed")

    def completed(
        self,
        name: str,
        key: PluginInstallationKeyV1,
    ) -> tuple[_RestoreEventT, str]:
        label = self.io.label
        if not _valid_digest(name):
            raise ValueError(f"{label} restore backup ID is invalid")
        _, deletion = self._admit(
            key, removal_error=f"{label} restore confirmation requires removal"
        )
        source, receipt = self._source(
            name,
            key,
            deletion.events,
            installation_error=f"{label} restore backup Installation changed",
            deletion_error=f"{label} restore confirmation lacks deletion",
        )
        restore_id = self.identity_for(key, name, receipt.receipt_id)
        completion = self.restore_journal().completed_for(restore_id)
        target = self.resolve_target(key)
        verify_posix_restored_target(self.private_base, target, source, io=self.io)
        current = self.capture_target(target)
        if current.root_identity is None:
            raise ValueError(f"{label} restored target is absent")
        return completion, current.target_id

    def confirm(
        self,
        key: PluginInstallationKeyV1,
        backup_id: str,
    ) -> _RestoreConfirmationT:
        completion, target_id = self.completed(backup_id, key)
        journal = self.confirmation_journal()
        return journal.record(
            self.create_confirmation(
                revision=journal.revision_for(completion.restore_id),
                installation_key=key,
                backup_id=backup_id,
                deletion_receipt_id=completion.deletion_receipt_id,
                restore_id=completion.restore_id,
                restore_completion_digest=completion.record_digest,
                restored_target_id=target_id,
            )
        )

    def verify_confirmation(
        self,
        key: PluginInstallationKeyV1,
        backup_id: str,
        confirmation_id: str,
    ) -> _RestoreConfirmationT:
        confirmation, _, _ = self._confirmed_restore(key, backup_id, confirmation_id)
        return confirmation

    def _confirmed_restore(
        self, key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str,
        *, stale_message: str | None = None,
    ) -> tuple[_RestoreConfirmationT, _RestoreEventT, str]:
        completion, target_id = self.completed(backup_id, key)
        confirmation = self.confirmation_journal().require_current(
            confirmation_id, key, backup_id, completion, target_id,
            message=stale_message or f"{self.io.label} restore confirmation is stale",
        )
        return confirmation, completion, target_id

    def restore(
        self,
        target: Path,
        name: str,
        key: PluginInstallationKeyV1,
        *,
        expected_plan: PrivateDataRestorePlan | None,
        prepare: PrivateTreePreparePort,
        result_factory: Callable[[str, str, str], _RestoreResultT],
        operator_submission: bool = False,
    ) -> _RestoreResultT:
        """Verify and restore the exact archive under the caller's offline fence."""
        if operator_submission and expected_plan is None:
            raise ValueError(f"{self.io.label} restore requires an accepted plan")
        desired, deletion = self._admit(
            key,
            removal_error=f"{self.io.label} restore requires a removed Installation",
            expected_plan=None if operator_submission else expected_plan,
        )
        expected_archive = (
            None if expected_plan is None else (
                expected_plan.source_target_id, expected_plan.deletion_receipt_id
            )
        )
        expected_target_state = None if expected_plan is None else expected_plan.target_state
        parent = self.backup_parent(key)
        private_base, io, codec = self.private_base, self.io, self.codec
        stage_prefix, stage_suffix = self.stage_prefix, self.stage_suffix
        stage_name = stage_prefix + name + stage_suffix
        with closing_descriptor(io.open_path(private_base, parent)) as parent_fd:
            receipt, source, deletion_receipt = _read_deleted_archive(
                parent_fd,
                name,
                key,
                io=io,
                codec=codec,
                deletion_events=deletion.events,
                installation_error=f"{io.label} restore Installation changed",
                deletion_error=f"{io.label} restore lacks completed deletion",
            )
            archive_evidence = (
                source.target_id,
                deletion_receipt.receipt_id,
            )
            if (
                not operator_submission
                and expected_archive is not None
                and expected_archive != archive_evidence
            ):
                raise ValueError(f"{io.label} restore plan evidence changed")
            archive_identity = metadata_identity(
                os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            )
            verify_private_archive(
                parent_fd, name, key, source, receipt, io=io, codec=codec
            )
            if operator_submission:
                assert expected_plan is not None
                target_present = self._observe_restore_target(target, source, name)
                if (
                    expected_archive != archive_evidence
                    or desired.inventory_revision != expected_plan.desired_inventory_revision
                    or (expected_target_state == "same_bytes" and not target_present)
                ):
                    raise ValueError(f"{io.label} restore plan is stale")
                if target_present and expected_target_state == "absent":
                    self.restore_journal().require_started(
                        self.identity_for(key, name, deletion_receipt.receipt_id),
                        error=f"{io.label} restore plan has no prior start",
                    )
            with closing_descriptor(io.open_directory(parent_fd, name)) as archive_fd:
                if metadata_identity(os.fstat(archive_fd)) != archive_identity:
                    raise ValueError(f"{io.label} restore archive changed")
                with closing_descriptor(
                    io.open_directory(archive_fd, codec.files_name)
                ) as files_fd:
                    io.verify_tree(files_fd, source.members)
                    prepare(target.parent, private_base=private_base, label="data")
                    existing_target = io.preflight_restore_target(
                        private_base,
                        target,
                        source.members,
                        stage_name=stage_name,
                        stage_prefix=stage_prefix,
                        stage_suffix=stage_suffix,
                    )
                    if expected_target_state == "same_bytes" and not existing_target:
                        raise ValueError(f"{io.label} restore target changed")
                    journal = self.restore_journal()
                    restore_id = self.identity_for(key, name, deletion_receipt.receipt_id)
                    if existing_target:
                        journal.require_started(
                            restore_id,
                            error=f"{io.label} existing data lacks restore start",
                        )
                    started = journal.begin(
                        key=key,
                        backup_id=name,
                        deletion_receipt_id=deletion_receipt.receipt_id,
                    )
                    if started.phase == "completed":
                        verify_posix_restored_target(private_base, target, source, io=io)
                        disposition = "already_present"
                    else:
                        prepare(target.parent, private_base=private_base, label="data")
                        disposition = io.restore_verified_tree(
                            private_base,
                            target,
                            source.members,
                            files_fd,
                            stage_name=stage_name,
                            stage_prefix=stage_prefix,
                            stage_suffix=stage_suffix,
                        )
                    io.verify_tree(files_fd, source.members)
                if metadata_identity(os.fstat(archive_fd)) != metadata_identity(
                    os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
                ):
                    raise ValueError(f"{io.label} restore archive changed")
                completed = (
                    started
                    if started.phase == "completed"
                    else journal.complete(started)
                )
                return result_factory(name, disposition, completed.restore_id)


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.private_data_backup"
)
