"""Fixed Windows archive-expiry execution in the existing PM action family.

Code supplies original domain policy and records. The borrowed restore scope,
Journal/receipts and native Archive/Tree IO remain their original authorities.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, ClassVar, Generic, Literal, Protocol, Self, TypeVar

from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.journal._record_sequence import read_numbered_records
from loushang.harness.journal.codec import decode_json_record
from loushang.harness.resources.packages._file_consumption import closing_descriptor
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages._private_tree_windows import (
    PrivateWindowsTreeIO,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
    open_windows_deletion_entry_at,
    open_windows_directory,
    windows_flush_directory,
    windows_listdir_at,
    windows_rename_open_directory_at,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    inspect_windows_product_private_directory_identity,
)

from ._private_data_backup_windows import (
    WindowsPrivateArchiveIO,
    WindowsPrivateArchiveSnapshot,
)
from ._private_data_deletion_windows import (
    require_finished_windows_deletion,
    require_windows_private_data_removal,
)
from ._private_data_expiry import (
    ExpiryHistoryEvent,
    ExpiryJournalTransitions,
    ExpiryPlan,
    _ExpiryConfirmation,
    expiry_acceptance_matches,
    matches_expiry_archive,
    plan_verified_backup_expiry,
    validate_expiry_history,
)
from ._private_data_records import WindowsPrivateArchiveSnapshotRecord, _valid_digest
from ._private_data_restore_windows import WindowsPrivateRestoreTransaction
from .private_data_backup import R
from .private_data_deletion import (
    PrivateDataDeletionTarget,
    latest_deleted_target_receipt,
)
from .records import PluginInstallationKeyV1


class _ExpiryEvent(ExpiryHistoryEvent, Protocol):
    @property
    def archive(self) -> WindowsPrivateArchiveSnapshot | None: ...
    def to_dict(self) -> dict[str, object]: ...
    @classmethod
    def from_dict(cls, value: object) -> Self: ...


_SourceT = TypeVar("_SourceT", bound=PrivateDataDeletionTarget)
_PlanT = TypeVar("_PlanT", bound=ExpiryPlan)
_ConfirmationT = TypeVar("_ConfirmationT", bound=_ExpiryConfirmation)
_ArchiveT = TypeVar("_ArchiveT", bound=WindowsPrivateArchiveSnapshotRecord[Any])
_EventT = TypeVar("_EventT", bound=_ExpiryEvent)


class WindowsPrivateExpiryTransaction(
    ExpiryJournalTransitions[_EventT],
    Generic[_PlanT, _ConfirmationT, _ArchiveT, _EventT, _SourceT, R],
):
    """One fixed original expiry action, no added state or runtime policy table."""

    __slots__ = ()
    _label: ClassVar[str]
    _tree_io: ClassVar[PrivateWindowsTreeIO]
    _archive_io: WindowsPrivateArchiveIO[_SourceT, R]
    _completed_phrase: ClassVar[str] = "already completed"
    _plan_type: type[_PlanT]
    _confirmation_type: type[_ConfirmationT]
    _archive_type: type[_ArchiveT]

    def confirm(
        self, plan: _PlanT, *, actor_id: str, policy_revision: str
    ) -> _ConfirmationT:
        if not isinstance(plan, self._plan_type):
            raise ValueError(f"{self._label} backup expiry plan is invalid")
        self._require_current_plan(plan)
        confirmation = self._confirmation_factory(
            plan, actor_id=actor_id, policy_revision=policy_revision
        )
        self._record_confirmation(plan, confirmation)
        return confirmation

    def _require_current_plan(self, plan: _PlanT) -> None:
        self._require_preview_binding()
        current = self._preview_plan(
            plan.installation_key, plan.backup_id, plan.confirmation_id
        )
        if current != plan:
            raise ValueError(f"{self._label} backup expiry plan changed")

    def _require_preview_binding(self) -> None:
        raise NotImplementedError

    def _preview_plan(
        self, key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str
    ) -> _PlanT:
        """Join the retained archive, latest deletion, and confirmed restore."""
        # Validate this Installation before reading the borrowed restore scope.
        self._backup_parent(key)
        restore = self.restore
        if (
            not _valid_digest(backup_id)
            or not isinstance(confirmation_id, str)
            or not confirmation_id.startswith(
                restore._confirmation_type._confirmation_prefix
            )
        ):
            raise ValueError(f"{self._label} backup expiry request is invalid")
        label = restore._label
        desired = restore._desired_state.snapshot()
        require_windows_private_data_removal(
            desired, key, error=f"{label} backup expiry requires removal"
        )
        receipt, source = self._archive_io.read_expiry_manifest(
            restore._backup_parent(key), backup_id, key, label=label
        )
        events = restore._deletion_history()
        require_finished_windows_deletion(events, label=label)
        deletion = latest_deleted_target_receipt(events, key, receipt.source_target_id)
        if deletion is None:
            raise ValueError(f"{label} backup expiry lacks deletion")
        plan = restore._plan_type(
            installation_key=key,
            backup_id=backup_id,
            deletion_receipt_id=deletion.receipt_id,
            source_target_id=source.target_id,
            desired_inventory_revision=desired.inventory_revision,
            target_state="absent",
        )
        plan = replace(
            plan, desired_inventory_revision=restore.completed_plan_revision_for(plan)
        )
        confirmation = restore.verify_confirmation(plan, confirmation_id)
        completion, restored = restore._completed_restore(plan)
        archive = self._capture_archive(key, backup_id, source, receipt)
        if archive.root_identity is None:
            raise ValueError(f"{label} backup archive disappeared")
        if restore.verify_confirmation(plan, confirmation_id) != confirmation:
            raise ValueError(f"{label} restore confirmation changed")
        return plan_verified_backup_expiry(
            self._plan_type,
            source,
            confirmation,
            completion,
            archive,
            key=key,
            backup_id=backup_id,
            backup_receipt_id=receipt.receipt_id,
            restored_target_id=restored.target_id,
            desired_inventory_revision=desired.inventory_revision,
        )

    def begin(
        self, plan: _PlanT, confirmation: _ConfirmationT, archive: _ArchiveT
    ) -> _EventT:
        if (
            not expiry_acceptance_matches(
                plan,
                confirmation,
                plan_type=self._plan_type,
                confirmation_type=self._confirmation_type,
            )
            or not isinstance(archive, self._archive_type)
            or not matches_expiry_archive(archive, plan)
        ):
            raise ValueError(f"{self._label} backup expiry start is invalid")
        self._require_current_plan(plan)
        return self._begin_current(plan, confirmation, archive)

    def advance(
        self, prior: _EventT, phase: Literal["renamed", "completed"]
    ) -> _EventT:
        if not isinstance(prior, self._event_factory) or phase not in {
            "renamed",
            "completed",
        }:
            raise ValueError(f"{self._label} backup expiry transition is invalid")
        return self._advance_current(prior, phase)

    def _backup_parent(self, key: PluginInstallationKeyV1) -> Path:
        raise NotImplementedError

    def _tombstone_name(self, plan: _PlanT, confirmation: _ConfirmationT) -> str:
        raise NotImplementedError

    def _require_pre_effect_archive(
        self, plan: _PlanT, parent_fd: int, acl: WindowsPrivateDirectoryAcl
    ) -> _ArchiveT:
        self._require_current_plan(plan)
        receipt, source = self._archive_io.read_manifest(parent_fd, plan.backup_id, acl)
        archive = self._capture_archive(
            plan.installation_key, plan.backup_id, source, receipt
        )
        if archive.target_id != plan.archive_target_id:
            raise ValueError(f"{self._label} backup archive changed")
        return archive

    def _capture_archive(
        self, key: PluginInstallationKeyV1, backup_id: str, source: _SourceT, receipt: R
    ) -> _ArchiveT:
        return self._archive_io.capture_archive(
            self._backup_parent(key), backup_id, key, source, receipt,
            snapshot_type=self._archive_type,
        )

    def _require_recovery_authority(self, plan: _PlanT) -> None:
        raise NotImplementedError

    def execute_expiry(self, plan: _PlanT, confirmation: _ConfirmationT) -> object:
        events, staged = self._scan()
        if not events or (
            events[-1].plan != plan or events[-1].confirmation != confirmation
        ):
            raise ValueError(f"{self._label} backup expiry is not confirmed")
        current = events[-1]
        parent_path = self._backup_parent(plan.installation_key)
        parent_identity = inspect_windows_product_private_directory_identity(
            parent_path
        )
        tombstone = self._tombstone_name(plan, confirmation)
        with WindowsPrivateDirectoryAcl() as acl:
            with closing_descriptor(
                open_windows_directory(
                    parent_path, share_delete=False, read_control=True
                )
            ) as parent_fd:
                acl.validate(parent_fd)
                if self._tree_io.directory_identity(parent_fd) != parent_identity:
                    raise ValueError(f"{self._label} backup parent changed")
                names = set(windows_listdir_at(parent_fd))
                if plan.backup_id in names and tombstone in names:
                    raise ValueError(f"{self._label} expiry tombstone collides")
                if current.phase == "completed":
                    if (
                        staged is not None
                        or plan.backup_id in names
                        or tombstone in names
                    ):
                        raise ValueError(f"{self._label} expired archive reappeared")
                    self._require_recovery_authority(plan)
                    assert current.receipt is not None
                    return current.receipt
                if current.phase == "confirmed" or (
                    current.phase == "started" and plan.backup_id in names
                ):
                    archive = self._require_pre_effect_archive(plan, parent_fd, acl)
                    if current.phase == "confirmed":
                        current = self.begin(plan, confirmation, archive)
                    elif current.archive != archive:
                        raise ValueError(f"{self._label} backup archive changed")
                self._require_recovery_authority(plan)
                if current.phase == "started":
                    current = self._rename_or_recover(
                        current, parent_fd, tombstone, acl
                    )
                if current.phase != "renamed" or current.archive is None:
                    raise ValueError(f"{self._label} expiry checkpoint changed")
                names = set(windows_listdir_at(parent_fd))
                if plan.backup_id in names:
                    raise ValueError(f"{self._label} backup archive reappeared")
                if tombstone in names:
                    self._archive_io.remove_expired_archive(
                        parent_fd,
                        parent_path / tombstone,
                        tombstone,
                        current.archive,
                        acl,
                    )
                if (
                    self._tree_io.directory_identity(parent_fd) != parent_identity
                    or plan.backup_id in windows_listdir_at(parent_fd)
                    or tombstone in windows_listdir_at(parent_fd)
                ):
                    raise ValueError(f"{self._label} backup expiry did not settle")
                completed = self.advance(current, "completed")
                assert completed.receipt is not None
                if (
                    self._tree_io.directory_identity(parent_fd) != parent_identity
                    or plan.backup_id in windows_listdir_at(parent_fd)
                    or tombstone in windows_listdir_at(parent_fd)
                ):
                    raise ValueError(f"{self._label} backup expiry did not settle")
                return completed.receipt

    def _rename_or_recover(
        self,
        started: _EventT,
        parent_fd: int,
        tombstone: str,
        acl: WindowsPrivateDirectoryAcl,
    ) -> _EventT:
        archive = started.archive
        if archive is None:
            raise ValueError(f"{self._label} expiry archive is missing")
        names = set(windows_listdir_at(parent_fd))
        original_visible = started.plan.backup_id in names
        tombstone_visible = tombstone in names
        if original_visible and tombstone_visible:
            raise ValueError(f"{self._label} expiry tombstone collides")
        if original_visible:
            with closing_descriptor(
                open_windows_deletion_entry_at(
                    parent_fd, started.plan.backup_id, directory=True
                )
            ) as source_fd:
                self._tree_io.require_directory(
                    source_fd, archive.root_identity[:2], acl
                )
                windows_rename_open_directory_at(
                    parent_fd,
                    source_fd,
                    tombstone,
                    expected_identity=archive.root_identity,
                )
            windows_flush_directory(parent_fd)
        elif not tombstone_visible:
            raise ValueError(f"{self._label} backup archive disappeared")
        self._archive_io.require_expiry_tombstone_subset(
            parent_fd,
            self._backup_parent(started.plan.installation_key) / tombstone,
            tombstone,
            archive,
            acl,
        )
        return self.advance(started, "renamed")

    _event_prefix: ClassVar[str]
    _max_events: ClassVar[int]
    _max_event_bytes: ClassVar[int]
    _event_factory: type[_EventT]
    _confirmation_factory: Callable[..., _ConfirmationT]
    _receipt_factory: Callable[..., object]
    restore: WindowsPrivateRestoreTransaction[Any, Any, Any, _SourceT, Any]
    _receipt_io: ClassVar[WindowsPrivateReceiptIO]

    @property
    def _state_root(self) -> Path:
        raise NotImplementedError

    def _decode_event(self, raw: bytes) -> _EventT:
        return decode_json_record(
            raw,
            self._event_factory.from_dict,
            label=f"{self._label} backup expiry event",
            duplicate_message=f"{self._label} backup expiry repeats a field",
        )

    def events(self) -> tuple[_EventT, ...]:
        events, staged = self._scan()
        if staged is not None:
            raise ValueError(f"{self._label} backup expiry event needs recovery")
        return events

    def _append_current(
        self,
        before: tuple[_EventT, ...],
        staged: int | None,
        event: _EventT,
    ) -> _EventT:
        self.restore._require_active()
        if len(before) >= self._max_events or staged not in {None, event.revision}:
            raise ValueError(f"{self._label} backup expiry event needs recovery")
        payload = canonical_json_bytes(event.to_dict()) + b"\n"
        if len(payload) > self._max_event_bytes:
            raise ValueError(f"{self._label} backup expiry event is too large")
        self._receipt_io.write_private_receipt(
            self._event_path(event.revision),
            payload,
            maximum_bytes=self._max_event_bytes,
        )
        after, debt = self._scan()
        if after != (*before, event) or debt is not None:
            raise ValueError(f"{self._label} backup expiry event changed")
        return event

    def _scan(
        self,
    ) -> tuple[tuple[_EventT, ...], int | None]:
        self.restore._require_active()

        def validate(raw: bytes, event: _EventT) -> None:
            if raw != canonical_json_bytes(event.to_dict()) + b"\n":
                raise ValueError(f"{self._label} backup expiry event changed")

        events, staged_revision = read_numbered_records(
            windows_listdir_at(self.restore.state_fd),
            prefix=self._event_prefix,
            max_records=self._max_events,
            label=f"{self._label} backup expiry",
            read_record=lambda revision: self._receipt_io.read_private_receipt(
                self._event_path(revision), maximum_bytes=self._max_event_bytes
            ),
            decode_record=self._decode_event,
            validate_record=validate,
            record_changed="event changed",
            invalid_revision="changed",
            invalid_sequence="sequence changed",
        )
        validate_expiry_history(events, label=self._label)
        return events, staged_revision

    def _event_path(self, revision: int) -> Path:
        return self._state_root / f"{self._event_prefix}{revision:08d}.json"
