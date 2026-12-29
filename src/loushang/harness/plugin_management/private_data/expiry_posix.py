"""Confirmed POSIX expiry and interrupted tombstone recovery."""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Literal, Protocol, TypeVar

from loushang.harness.plugin_management.private_data.expiry import (
    ExpiryHistoryEvent,
    ExpiryPlan,
)
from loushang.harness.resources.packages._file_consumption import closing_descriptor
from loushang.harness.resources.packages._private_tree_posix import (
    PrivatePosixTreeIO,
    metadata_identity,
)
from loushang.harness.resources.packages._tree_observation import (
    PrivateTreeSnapshot as PrivateBackupSource,
)
from loushang.harness.resources.packages._tree_observation import (
    require_tree_subset,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_materialization import (
    _entry_exists,
    _rename_directory_noreplace,
)
from loushang.harness.sdk_surface import _restore_module_identities

from .archive import R, S
from .restore_posix import (
    PosixPrivateDataRestore,
    _RestoreConfirmationT,
    _RestoreEventT,
    _RestoreSourceT,
)


class _Event(ExpiryHistoryEvent, Protocol):
    @property
    def archive(self) -> PrivateBackupSource | None: ...


_PlanT = TypeVar("_PlanT", bound=ExpiryPlan)
_ConfirmationT = TypeVar("_ConfirmationT")
_EventT = TypeVar("_EventT", bound=_Event)
_P_contra = TypeVar("_P_contra", contravariant=True)
_C_contra = TypeVar("_C_contra", contravariant=True)
_A_contra = TypeVar("_A_contra", contravariant=True)
_E = TypeVar("_E")


class ExpiryJournal(Protocol[_P_contra, _C_contra, _A_contra, _E]):
    def events(self) -> tuple[_E, ...]: ...
    def begin(
        self, plan: _P_contra, confirmation: _C_contra, archive: _A_contra
    ) -> _E: ...
    def advance(self, prior: _E, phase: Literal["renamed", "completed"]) -> _E: ...


def execute_posix_expiry(
    plan: _PlanT,
    confirmation: _ConfirmationT,
    journal: ExpiryJournal[_PlanT, _ConfirmationT, _RestoreSourceT, _EventT],
    *,
    restores: PosixPrivateDataRestore[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT],
    before_pre_effect: Callable[[], object],
    tombstone_name: Callable[[], str],
) -> object:
    io = restores.io
    events = journal.events()
    if not events or (
        events[-1].plan != plan or events[-1].confirmation != confirmation
    ):
        raise ValueError(f"{io.label} backup expiry is not confirmed")
    current = events[-1]
    key = plan.installation_key
    parent_path = restores.backup_parent(key)

    def capture() -> _RestoreSourceT:
        return restores.capture_target(restores.backup_parent(key) / tombstone)

    with closing_descriptor(io.open_path(restores.private_base, parent_path)) as parent_fd:
        tombstone = tombstone_name()
        if metadata_identity(os.fstat(parent_fd)) != metadata_identity(
            parent_path.lstat()
        ):
            raise ValueError(f"{io.label} backup expiry parent changed")
        if current.phase == "completed":
            if _entry_exists(parent_fd, plan.backup_id) or _entry_exists(
                parent_fd, tombstone
            ):
                raise ValueError(f"{io.label} expired backup reappeared")
            assert current.receipt is not None
            return current.receipt
        if current.phase == "confirmed" or (
            current.phase == "started" and _entry_exists(parent_fd, plan.backup_id)
        ):
            before_pre_effect()
            archive = restores.require_current_expiry_archive(plan)
            if current.phase == "confirmed":
                current = journal.begin(plan, confirmation, archive)
            elif current.archive != archive:
                raise ValueError(f"{io.label} backup expiry archive changed")
        restores.require_expiry_recovery(plan)
        if current.phase == "started":
            current = _rename_or_recover(
                journal, current, parent_fd, tombstone, io=io, capture=capture
            )
        if current.phase != "renamed" or current.archive is None:
            raise ValueError(f"{io.label} backup expiry checkpoint changed")
        if _entry_exists(parent_fd, tombstone):
            remove_expiry_tombstone(
                parent_fd,
                tombstone,
                current.archive,
                plan.backup_id,
                io=io,
                capture=capture,
            )
        elif _entry_exists(parent_fd, plan.backup_id):
            raise ValueError(f"{io.label} backup expiry archive reappeared")
        completed = journal.advance(current, "completed")
        assert completed.receipt is not None
        return completed.receipt


def _rename_or_recover(
    journal: ExpiryJournal[_PlanT, _ConfirmationT, S, _EventT],
    started: _EventT,
    parent_fd: int,
    tombstone: str,
    *,
    io: PrivatePosixTreeIO,
    capture: Callable[[], PrivateBackupSource],
) -> _EventT:
    plan = started.plan
    assert started.archive is not None
    original_visible = _entry_exists(parent_fd, plan.backup_id)
    tombstone_visible = _entry_exists(parent_fd, tombstone)
    if original_visible and tombstone_visible:
        raise ValueError(f"{io.label} backup expiry tombstone collides")
    if original_visible:
        with closing_descriptor(
            io.open_directory(parent_fd, plan.backup_id)
        ) as archive_fd:
            if metadata_identity(os.fstat(archive_fd)) != plan.archive_root_identity:
                raise ValueError(f"{io.label} backup expiry archive changed")
            _rename_directory_noreplace(parent_fd, plan.backup_id, parent_fd, tombstone)
            os.fsync(parent_fd)
            if (
                metadata_identity(os.fstat(archive_fd))[:3]
                != metadata_identity(
                    os.stat(tombstone, dir_fd=parent_fd, follow_symlinks=False)
                )[:3]
            ):
                raise ValueError(f"{io.label} backup expiry rename changed")
    elif not tombstone_visible:
        raise ValueError(f"{io.label} backup expiry archive disappeared")
    require_expiry_tombstone_subset(
        parent_fd,
        tombstone,
        started.archive,
        io=io,
        capture=capture,
    )
    return journal.advance(started, "renamed")


def require_expiry_tombstone_subset(
    parent_fd: int,
    tombstone: str,
    original: PrivateBackupSource,
    *,
    io: PrivatePosixTreeIO,
    capture: Callable[[], PrivateBackupSource],
) -> PrivateBackupSource:
    if original.root_identity is None:
        raise ValueError(f"{io.label} backup expiry archive was absent")
    with closing_descriptor(io.open_directory(parent_fd, tombstone)) as tombstone_fd:
        if (
            metadata_identity(os.fstat(tombstone_fd))[:3] != original.root_identity[:3]
            or metadata_identity(
                os.stat(tombstone, dir_fd=parent_fd, follow_symlinks=False)
            )[:3]
            != original.root_identity[:3]
        ):
            raise ValueError(f"{io.label} backup expiry tombstone changed")
    remaining = capture()
    require_tree_subset(remaining, original, label=f"{io.label} private-data")
    return remaining


def remove_expiry_tombstone(
    parent_fd: int,
    tombstone: str,
    original: PrivateBackupSource,
    backup_id: str,
    *,
    io: PrivatePosixTreeIO,
    capture: Callable[[], PrivateBackupSource],
) -> None:
    if _entry_exists(parent_fd, backup_id):
        raise ValueError(f"{io.label} backup expiry archive reappeared")
    remaining = require_expiry_tombstone_subset(
        parent_fd, tombstone, original, io=io, capture=capture
    )
    with closing_descriptor(io.open_directory(parent_fd, tombstone)) as tombstone_fd:
        if (
            original.root_identity is None
            or metadata_identity(os.fstat(tombstone_fd))[:3]
            != (original.root_identity[:3])
        ):
            raise ValueError(f"{io.label} backup expiry tombstone changed")
        io.remove_members(tombstone_fd, remaining.members, original)
        if os.listdir(tombstone_fd):
            raise ValueError(f"{io.label} backup expiry tombstone is not empty")
        os.fsync(tombstone_fd)
    if (
        original.root_identity is None
        or metadata_identity(
            os.stat(tombstone, dir_fd=parent_fd, follow_symlinks=False)
        )[:3]
        != original.root_identity[:3]
    ):
        raise ValueError(f"{io.label} backup expiry tombstone changed")
    os.rmdir(tombstone, dir_fd=parent_fd)
    os.fsync(parent_fd)
    if _entry_exists(parent_fd, backup_id):
        raise ValueError(f"{io.label} backup expiry archive reappeared")


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.private_data_backup"
)
