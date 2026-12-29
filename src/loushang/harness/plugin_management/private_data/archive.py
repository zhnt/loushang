"""Retention, verification and enumeration of rooted private archives."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Generic, Protocol, Self, TypeVar

from loushang.foundation.json import _unique_json_object_hook
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.plugin_management.private_data.deletion import (
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionReceiptV1,
    PrivateDataDeletionTarget,
    latest_deleted_target_receipt,
)
from loushang.harness.plugin_management.private_data.records import (
    PRIVATE_DATA_INSTALLATION_KEY_FIELD,
    PrivateDataRecordWire,
    _valid_digest,
    private_data_identity_digest,
)
from loushang.harness.resources.packages._file_consumption import closing_descriptor
from loushang.harness.resources.packages._private_tree_posix import (
    PrivatePosixTreeIO,
    metadata_identity,
)
from loushang.harness.resources.packages._tree_observation import (
    MetadataIdentity,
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
from loushang.harness.sdk_surface import _restore_module_identities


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


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.private_data_backup"
)
