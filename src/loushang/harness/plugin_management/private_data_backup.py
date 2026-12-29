"""Retained private archives over original rooted tree and publication owners."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Generic, Literal, Protocol, Self, TypeVar

from loushang.foundation.json import _unique_json_object_hook
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.plugin_management.state.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.resources.packages._file_consumption import closing_descriptor
from loushang.harness.resources.packages._private_tree_posix import (
    PrivatePosixTreeIO,
    metadata_identity,
)
from loushang.harness.resources.packages._tree_observation import (
    MetadataIdentity,
    require_tree_subset,
)
from loushang.harness.resources.packages._tree_observation import (
    PrivateTreeSnapshot as PrivateBackupSource,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_materialization import (
    _entry_exists,
    _rename_directory_noreplace,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)

from ._private_data_expiry import (
    ExpiryHistoryEvent,
    ExpiryPlan,
    matches_expiry_archive,
    plan_verified_backup_expiry,
    require_expiry_restore_history,
)
from ._private_data_records import (
    PRIVATE_DATA_INSTALLATION_KEY_FIELD,
    PrivateDataRecordWire,
    _valid_digest,
    private_data_identity_digest,
)
from .private_data_deletion import (
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionReceiptV1,
    PrivateDataDeletionTarget,
    latest_deleted_target_receipt,
)
from .private_data_restore_journal import (
    PrivateDataRestoreConfirmation,
    PrivateDataRestoreConfirmationJournal,
    PrivateDataRestoreEvent,
    PrivateDataRestoreJournal,
)


class PrivateBackupReceipt(Protocol):
    @property
    def backup_id(self) -> str: ...

    @property
    def installation_key(self) -> PluginInstallationKeyV1: ...

    @property
    def source_target_id(self) -> str: ...

    @property
    def receipt_id(self) -> str: ...


@dataclass(frozen=True, init=False, repr=False, eq=False)
class PrivateDataBackupReceiptWire(PrivateDataRecordWire):
    """Validate and issue receipts for exact archived Installation data."""

    __slots__ = ()
    _plugin_id: ClassVar[str]
    _label: ClassVar[str]
    _backup_domain: ClassVar[bytes]
    _receipt_prefix: ClassVar[str]

    installation_key: PluginInstallationKeyV1
    source_target_id: str
    backup_id: str
    file_count: int
    byte_count: int
    receipt_id: str
    receipt_version: int = 1

    def __post_init__(self) -> None:
        if (
            not isinstance(self.installation_key, PluginInstallationKeyV1)
            or self.installation_key.plugin_id != self._plugin_id
            or not isinstance(self.source_target_id, str)
            or not self.source_target_id.startswith("present:")
            or not _valid_digest(self.backup_id)
            or type(self.file_count) is not int
            or self.file_count < 0
            or type(self.byte_count) is not int
            or self.byte_count < 0
            or self.receipt_id != self._receipt_prefix + self.backup_id
            or self.receipt_version != 1
        ):
            raise ValueError(f"{self._label} backup receipt is invalid")

    @classmethod
    def _backup_id_for(
        cls, key: PluginInstallationKeyV1, source: PrivateDataDeletionTarget
    ) -> str:
        return private_data_identity_digest(
            cls._backup_domain,
            {"installationKey": key.to_dict(), "sourceTargetId": source.target_id},
        )

    @classmethod
    def _create(
        cls, key: PluginInstallationKeyV1, source: PrivateDataDeletionTarget
    ) -> Self:
        identity = cls._backup_id_for(key, source)
        create: Callable[..., Self] = cls
        return create(
            installation_key=key,
            source_target_id=source.target_id,
            backup_id=identity,
            file_count=sum(item.kind == "file" for item in source.members),
            byte_count=sum(
                item.identity[3] for item in source.members if item.kind == "file"
            ),
            receipt_id=cls._receipt_prefix + identity,
        )


PrivateDataBackupReceiptWire._bind_wire_schema(PRIVATE_DATA_INSTALLATION_KEY_FIELD)


S = TypeVar("S", bound=PrivateBackupSource)
R = TypeVar("R", bound=PrivateBackupReceipt)


class PrivateArchiveCodec(Protocol[S, R]):
    @property
    def receipt_for(self) -> Callable[[PluginInstallationKeyV1, S], R]: ...

    @property
    def max_manifest_bytes(self) -> int: ...

    @property
    def files_name(self) -> str: ...

    @property
    def manifest_name(self) -> str: ...

    @property
    def stage_suffix(self) -> str: ...

    def encode(self, key: PluginInstallationKeyV1, source: S, receipt: R) -> bytes: ...

    def decode(self, raw: bytes) -> tuple[R, S]: ...


class _ManifestSource(PrivateDataDeletionTarget, Protocol):
    @classmethod
    def from_dict(cls, value: object) -> Self: ...
    def to_dict(self) -> dict[str, object]: ...


_ManifestSourceT = TypeVar("_ManifestSourceT", bound=_ManifestSource)
_ManifestReceiptT = TypeVar("_ManifestReceiptT", bound=PrivateDataBackupReceiptWire)


@dataclass(frozen=True, slots=True)
class PrivateArchiveManifestCodec(Generic[_ManifestSourceT, _ManifestReceiptT]):
    """Share manifest identity checks while retaining each platform's read rules."""

    source_type: type[_ManifestSourceT]
    receipt_type: type[_ManifestReceiptT]
    windows: bool

    max_manifest_bytes = 4 * 1024 * 1024
    files_name = "files"
    manifest_name = "manifest.json"
    stage_suffix = ".staging"

    @property
    def receipt_for(self) -> Callable[[PluginInstallationKeyV1, _ManifestSourceT], _ManifestReceiptT]:
        return self.receipt_type._create

    def encode(
        self,
        key: PluginInstallationKeyV1,
        source: _ManifestSourceT,
        receipt: _ManifestReceiptT,
    ) -> bytes:
        if not self.windows and receipt.installation_key != key:
            raise ValueError(f"{self.receipt_type._label} backup Installation changed")
        return canonical_json_bytes(
            {"receipt": receipt.to_dict(), "source": source.to_dict()}
        ) + b"\n"

    def decode(self, raw: bytes) -> tuple[_ManifestReceiptT, _ManifestSourceT]:
        label = self.receipt_type._label
        duplicate_error = (
            "has duplicate fields" if self.windows else "has a duplicate JSON key"
        )
        try:
            document = json.loads(
                (bytes(raw) if self.windows else raw).decode("utf-8"),
                object_pairs_hook=_unique_json_object_hook(
                    lambda: f"{label} backup manifest {duplicate_error}"
                ),
            )
        except (UnicodeError, json.JSONDecodeError) as exc:
            if not self.windows:
                raise
            raise ValueError(f"{label} backup manifest is invalid") from exc
        if type(document) is not dict or set(document) != {"receipt", "source"}:
            raise ValueError(f"{label} backup manifest fields are invalid")
        source = self.source_type.from_dict(document["source"])
        receipt = self.receipt_type.from_dict(document["receipt"])
        if (
            receipt.source_target_id != source.target_id
            or receipt.backup_id != self.receipt_type._backup_id_for(receipt.installation_key, source)
            or (self.windows and bytes(raw) != canonical_json_bytes(document) + b"\n")
        ):
            changed = "identity" if self.windows else "target"
            raise ValueError(f"{label} backup manifest {changed} changed")
        return receipt, source


class PrivateTreePreparePort(Protocol):
    def __call__(self, path: Path, *, private_base: Path, label: str) -> None: ...


def read_private_archive(
    parent_fd: int,
    name: str,
    *,
    io: PrivatePosixTreeIO,
    codec: PrivateArchiveCodec[S, R],
) -> tuple[R, S]:
    return codec.decode(
        io.read_manifest_bytes(
            parent_fd, name, codec.manifest_name, codec.max_manifest_bytes
        )
    )


def verify_private_archive(
    parent_fd: int,
    name: str,
    key: PluginInstallationKeyV1,
    source: S,
    receipt: R,
    *,
    io: PrivatePosixTreeIO,
    codec: PrivateArchiveCodec[S, R],
) -> None:
    with closing_descriptor(io.open_directory(parent_fd, name)) as archive_fd:
        if set(os.listdir(archive_fd)) != {codec.files_name, codec.manifest_name}:
            raise ValueError(f"{io.label} backup archive members changed")
        actual_receipt, actual_source = read_private_archive(
            parent_fd, name, io=io, codec=codec
        )
        if (
            actual_receipt != receipt
            or actual_source != source
            or receipt.installation_key != key
        ):
            raise ValueError(f"{io.label} backup manifest changed")
        with closing_descriptor(
            io.open_directory(archive_fd, codec.files_name)
        ) as files_fd:
            io.verify_tree(files_fd, source.members)


def matches_private_archive_identity(
    receipt: PrivateBackupReceipt, key: PluginInstallationKeyV1, name: str
) -> bool:
    return receipt.installation_key == key and receipt.backup_id == name


def _read_verified_retained_archive(
    parent_fd: int,
    name: str,
    key: PluginInstallationKeyV1,
    *,
    io: PrivatePosixTreeIO,
    codec: PrivateArchiveCodec[S, R],
    installation_error: str,
) -> tuple[R, S]:
    receipt, source = read_private_archive(parent_fd, name, io=io, codec=codec)
    if not matches_private_archive_identity(receipt, key, name):
        raise ValueError(installation_error)
    verify_private_archive(parent_fd, name, key, source, receipt, io=io, codec=codec)
    return receipt, source


def verify_retained_private_archive(
    private_base: Path,
    parent: Path,
    name: str,
    key: PluginInstallationKeyV1,
    *,
    io: PrivatePosixTreeIO,
    codec: PrivateArchiveCodec[S, R],
    installation_error: str,
) -> R:
    """Open one exact retained archive through the configured rooted I/O."""
    with closing_descriptor(io.open_path(private_base, parent)) as parent_fd:
        receipt, _ = _read_verified_retained_archive(
            parent_fd,
            name,
            key,
            io=io,
            codec=codec,
            installation_error=installation_error,
        )
        return receipt


def require_deleted_archive_receipt(
    receipt: PrivateBackupReceipt,
    name: str,
    key: PluginInstallationKeyV1,
    *,
    deletion_events: Callable[
        [], Sequence[PluginPrivateDataDeletionEventV1[PrivateDataDeletionTarget]]
    ],
    installation_error: str,
    deletion_error: str,
) -> PluginPrivateDataDeletionReceiptV1:
    if not matches_private_archive_identity(receipt, key, name):
        raise ValueError(installation_error)
    deletion = latest_deleted_target_receipt(
        deletion_events(), key, receipt.source_target_id
    )
    if deletion is None:
        raise ValueError(deletion_error)
    return deletion


def _read_deleted_archive(
    parent_fd: int,
    name: str,
    key: PluginInstallationKeyV1,
    *,
    io: PrivatePosixTreeIO,
    codec: PrivateArchiveCodec[S, R],
    deletion_events: Callable[
        [], Sequence[PluginPrivateDataDeletionEventV1[PrivateDataDeletionTarget]]
    ],
    installation_error: str,
    deletion_error: str,
) -> tuple[R, S, PluginPrivateDataDeletionReceiptV1]:
    receipt, source = read_private_archive(parent_fd, name, io=io, codec=codec)
    deletion = require_deleted_archive_receipt(
        receipt,
        name,
        key,
        deletion_events=deletion_events,
        installation_error=installation_error,
        deletion_error=deletion_error,
    )
    return receipt, source, deletion


def verify_posix_restored_target(
    private_base: Path,
    target: Path,
    source: PrivateBackupSource,
    *,
    io: PrivatePosixTreeIO,
) -> None:
    with closing_descriptor(io.open_path(private_base, target)) as target_fd:
        io.verify_tree(target_fd, source.members)


def inspect_private_expiry_archive(
    private_base: Path,
    parent: Path,
    name: str,
    key: PluginInstallationKeyV1,
    *,
    io: PrivatePosixTreeIO,
    codec: PrivateArchiveCodec[S, R],
    recapture: Callable[[], S],
    installation_error: str,
    changed_error: str,
) -> tuple[R, S, MetadataIdentity, S]:
    """Compare the open archive with its visible path, then recapture after close."""
    with closing_descriptor(io.open_path(private_base, parent)) as parent_fd:
        receipt, source = _read_verified_retained_archive(
            parent_fd, name, key, io=io, codec=codec, installation_error=installation_error
        )
        with closing_descriptor(io.open_directory(parent_fd, name)) as archive_fd:
            identity = metadata_identity(os.fstat(archive_fd))
            if identity != metadata_identity(
                os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            ):
                raise ValueError(changed_error)
    snapshot = recapture()
    if snapshot.root_identity != identity or snapshot.root_identity is None:
        raise ValueError(changed_error)
    return receipt, source, identity, snapshot


def retain_private_archive(
    source_root: Path,
    key: PluginInstallationKeyV1,
    *,
    private_base: Path,
    parent_for: Callable[[], Path],
    io: PrivatePosixTreeIO,
    codec: PrivateArchiveCodec[S, R],
    capture_source: Callable[[Path], S],
    prepare: PrivateTreePreparePort,
) -> R:
    """Caller owns its original maintenance admission and Product selection."""
    source = capture_source(source_root)
    if source.root_identity is None:
        raise ValueError(f"{io.label} private-data source is absent")
    receipt = codec.receipt_for(key, source)
    backup_parent = parent_for()
    prepare(backup_parent, private_base=private_base, label="backup")
    with closing_descriptor(io.open_path(private_base, backup_parent)) as parent_fd:
        if metadata_identity(os.fstat(parent_fd)) != metadata_identity(
            backup_parent.lstat()
        ):
            raise ValueError(f"{io.label} backup parent changed")
        final_name = receipt.backup_id
        stage_name = final_name + codec.stage_suffix
        if not _entry_exists(parent_fd, final_name):
            io.mkdir(parent_fd, stage_name)
            with closing_descriptor(io.open_directory(parent_fd, stage_name)) as stage_fd:
                io.mkdir(stage_fd, codec.files_name)
                with closing_descriptor(
                    io.open_directory(stage_fd, codec.files_name)
                ) as files_fd:
                    io.copy_members(
                        source_root,
                        source.root_identity,
                        source.members,
                        files_fd,
                        private_base=private_base,
                    )
                    if capture_source(source_root) != source:
                        raise ValueError(f"{io.label} backup source changed")
                    io.verify_tree(files_fd, source.members)
                io.write_file(
                    stage_fd, codec.manifest_name, codec.encode(key, source, receipt)
                )
                os.fsync(stage_fd)
            _rename_directory_noreplace(parent_fd, stage_name, parent_fd, final_name)
            os.fsync(parent_fd)
        verify_private_archive(
            parent_fd, final_name, key, source, receipt, io=io, codec=codec
        )
        return receipt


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


def _retained_private_archive_names(
    names: Iterable[str],
    *,
    label: str,
    allowed_tombstone: str | None,
    staging_suffix: str | None = None,
) -> Iterator[str]:
    """Validate names in read order so an earlier archive can fail first."""
    for name in sorted(names):
        if (staging_suffix is not None and name.endswith(staging_suffix)) or name == allowed_tombstone:
            continue
        if not _valid_digest(name):
            raise ValueError(f"{label} backup member is unexpected")
        yield name


def enumerate_private_archives(
    private_base: Path,
    parent: Path,
    key: PluginInstallationKeyV1,
    *,
    io: PrivatePosixTreeIO,
    codec: PrivateArchiveCodec[S, R],
    allowed_tombstone: str | None = None,
) -> tuple[R, ...]:
    try:
        parent_fd = io.open_path(private_base, parent)
    except FileNotFoundError:
        return ()
    try:
        receipts: list[R] = []
        for name in _retained_private_archive_names(
            os.listdir(parent_fd),
            label=io.label,
            allowed_tombstone=allowed_tombstone,
            staging_suffix=codec.stage_suffix,
        ):
            receipt, _ = _read_verified_retained_archive(
                parent_fd,
                name,
                key,
                io=io,
                codec=codec,
                installation_error=f"{io.label} backup identity changed",
            )
            receipts.append(receipt)
        return tuple(receipts)
    finally:
        os.close(parent_fd)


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
