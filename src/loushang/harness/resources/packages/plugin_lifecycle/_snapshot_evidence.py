"""Authenticate immutable pre-B snapshots through their native read owners."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from hashlib import sha256
from typing import Generic, Literal, Protocol, TypeVar

from loushang.harness.resources.packages._file_consumption import closing_descriptor

from .records import canonical_json_bytes
from .snapshot_records import (
    PACKAGE_PRE_B_SNAPSHOT_DOMAINS,
    PackageOfflineRestoreError,
    PackageOfflineRestoreSnapshotEvidenceV1,
)

_EVIDENCE_SUFFIX = ".evidence.json"
_MAX_EVIDENCE_BYTES = 64 * 1024
_PAYLOAD_NAME = "payload"
_STATE_MANIFEST_NAME = "state-manifest.json"
_MAX_STATE_MANIFEST_BYTES = 1024 * 1024
_NativeIdentity = tuple[int, int]
_EntryKind = Literal["directory", "file"]


@dataclass(frozen=True, slots=True)
class _TreeEntry:
    logical_path: str
    kind: _EntryKind
    mode: int
    content_digest: str | None = None
    byte_count: int | None = None

    def to_dict(self) -> dict[str, object]:
        if self.kind == "directory":
            return {
                "kind": self.kind,
                "logicalPath": self.logical_path,
                "mode": self.mode,
            }
        return {
            "byteCount": self.byte_count,
            "contentDigest": self.content_digest,
            "kind": self.kind,
            "logicalPath": self.logical_path,
            "mode": self.mode,
        }


@dataclass(frozen=True, slots=True)
class _TreeInspection:
    entries: tuple[_TreeEntry, ...]
    identities: dict[tuple[str, ...], _NativeIdentity]
    tree_digest: str
    entry_count: int
    byte_count: int


class _SnapshotRoot(Protocol):
    @property
    def descriptor(self) -> int: ...

    def assert_visible(self) -> None: ...
    def close(self) -> None: ...


class _SnapshotBundle(Protocol):
    @property
    def bundle_fd(self) -> int: ...

    @property
    def payload_fd(self) -> int: ...

    @property
    def inspection(self) -> _TreeInspection: ...

    def close(self) -> None: ...


_RootT = TypeVar("_RootT", bound=_SnapshotRoot)
_BundleT = TypeVar("_BundleT", bound=_SnapshotBundle)
_RootContra = TypeVar("_RootContra", contravariant=True)
_BundleContra = TypeVar("_BundleContra", contravariant=True)
_BundleCo = TypeVar("_BundleCo", covariant=True)


class _ReadFile(Protocol):
    def __call__(
        self, fd: int, name: str, /, *, maximum_bytes: int
    ) -> tuple[bytes, _NativeIdentity]: ...


class _InspectTree(Protocol):
    def __call__(
        self,
        fd: int,
        /,
        *,
        maximum_entries: int,
        maximum_bytes: int,
        maximum_depth: int,
    ) -> _TreeInspection: ...


@dataclass(frozen=True, slots=True)
class _SnapshotBundleReader(Generic[_BundleT]):
    """Prove the bundle and payload around each native snapshot operation."""

    list_directory: Callable[[int], Iterable[str]]
    open_directory: Callable[[int, str], int]
    inspect_tree: _InspectTree
    read_file: _ReadFile
    check_manifest: Callable[[bytes, PackageOfflineRestoreSnapshotEvidenceV1], None]
    make_bundle: Callable[[int, int, _TreeInspection], _BundleT]

    def _require_members(self, bundle_fd: int) -> None:
        if set(self.list_directory(bundle_fd)) != {_PAYLOAD_NAME, _STATE_MANIFEST_NAME}:
            raise OSError("Snapshot bundle membership changed")

    def _inspect(
        self,
        payload_fd: int,
        snapshot: PackageOfflineRestoreSnapshotEvidenceV1,
        depth: int,
    ) -> _TreeInspection:
        return self.inspect_tree(
            payload_fd,
            maximum_entries=snapshot.snapshot.entry_count,
            maximum_bytes=snapshot.snapshot.byte_count,
            maximum_depth=depth,
        )

    def _read_manifest(self, bundle_fd: int) -> bytes:
        raw, _ = self.read_file(
            bundle_fd, _STATE_MANIFEST_NAME, maximum_bytes=_MAX_STATE_MANIFEST_BYTES
        )
        return raw

    def open(
        self,
        source_root: _SnapshotRoot,
        snapshot: PackageOfflineRestoreSnapshotEvidenceV1,
        *,
        maximum_depth: int,
    ) -> _BundleT:
        bundle_fd: int | None = None
        payload_fd: int | None = None
        try:
            bundle_fd = self.open_directory(
                source_root.descriptor, snapshot.snapshot.snapshot_id
            )
            self._require_members(bundle_fd)
            payload_fd = self.open_directory(bundle_fd, _PAYLOAD_NAME)
            inspection = self._inspect(payload_fd, snapshot, maximum_depth)
            if (
                inspection.tree_digest != snapshot.snapshot_tree_digest
                or inspection.entry_count != snapshot.snapshot.entry_count
                or inspection.byte_count != snapshot.snapshot.byte_count
            ):
                raise OSError("Snapshot payload identity changed")
            self.check_manifest(self._read_manifest(bundle_fd), snapshot)
            return self.make_bundle(bundle_fd, payload_fd, inspection)
        except Exception as exc:
            if payload_fd is not None:
                os.close(payload_fd)
            if bundle_fd is not None:
                os.close(bundle_fd)
            raise PackageOfflineRestoreError(
                "Authenticated Package snapshot bundle is invalid",
                code="package_offline_restore_snapshot_invalid",
                evidence_ref=snapshot.evidence_id,
            ) from exc

    def recheck(
        self,
        source: _BundleT,
        snapshot: PackageOfflineRestoreSnapshotEvidenceV1,
        *,
        maximum_depth: int,
    ) -> None:
        try:
            self._require_members(source.bundle_fd)
            observed = self._inspect(source.payload_fd, snapshot, maximum_depth)
            if observed.entries != source.inspection.entries:
                raise OSError("Snapshot tree changed during restore")
            if (
                sha256(self._read_manifest(source.bundle_fd)).hexdigest()
                != snapshot.state_manifest_digest
            ):
                raise OSError("Snapshot state manifest changed during restore")
        except Exception as exc:
            raise PackageOfflineRestoreError(
                "Authenticated Package snapshot changed during restore",
                code="package_offline_restore_snapshot_invalid",
                evidence_ref=snapshot.evidence_id,
            ) from exc


class _ReadJson(Protocol):
    def __call__(self, raw: bytes, /, *, name: str) -> dict[str, object]: ...


class _ValidateLimit(Protocol):
    def __call__(self, value: int, /, *, name: str) -> int: ...


class _OpenBundle(Protocol[_RootContra, _BundleCo]):
    def __call__(
        self,
        root: _RootContra,
        evidence: PackageOfflineRestoreSnapshotEvidenceV1,
        /,
        *,
        maximum_depth: int,
    ) -> _BundleCo: ...


class _RecheckBundle(Protocol[_BundleContra]):
    def __call__(
        self,
        bundle: _BundleContra,
        evidence: PackageOfflineRestoreSnapshotEvidenceV1,
        /,
        *,
        maximum_depth: int,
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class _SnapshotReadIO(Generic[_RootT, _BundleT]):
    entry_exists: Callable[[int, str], bool]
    read_file: _ReadFile
    read_json: _ReadJson
    open_directory: Callable[[int, str], int]
    validate_member_name: Callable[[str], None]
    validate_limit: _ValidateLimit
    open_bundle: _OpenBundle[_RootT, _BundleT]
    require_domains: Callable[[int], None]
    recheck_bundle: _RecheckBundle[_BundleT]


class _EpochSnapshotEvidenceStore(Generic[_RootT, _BundleT]):
    """Share proof and read ordering while pinning roots and files natively."""

    _io: _SnapshotReadIO[_RootT, _BundleT]
    _store_id: str
    _maximum_entries: int
    _maximum_bytes: int
    _maximum_depth: int
    _exact_receipt_type = False
    _exact_member_type = False
    _translate_member_errors = False

    def _open_read_root(self) -> _RootT:
        raise NotImplementedError

    def _verify_bundle(
        self, root: _RootT, evidence: PackageOfflineRestoreSnapshotEvidenceV1
    ) -> None:
        with closing(
            self._io.open_bundle(root, evidence, maximum_depth=self._maximum_depth)
        ) as bundle:
            self._io.require_domains(bundle.payload_fd)

    def snapshot(
        self, snapshot_receipt_id: str
    ) -> PackageOfflineRestoreSnapshotEvidenceV1 | None:
        valid_type = (
            type(snapshot_receipt_id) is str
            if self._exact_receipt_type
            else isinstance(snapshot_receipt_id, str)
        )
        if (
            not valid_type
            or len(snapshot_receipt_id) != 64
            or any(char not in "0123456789abcdef" for char in snapshot_receipt_id)
        ):
            raise ValueError("Package snapshot receipt identity is invalid")
        with closing(self._open_read_root()) as root:
            name = snapshot_receipt_id + _EVIDENCE_SUFFIX
            if not self._io.entry_exists(root.descriptor, name):
                return None
            raw, _ = self._io.read_file(
                root.descriptor, name, maximum_bytes=_MAX_EVIDENCE_BYTES
            )
            evidence = PackageOfflineRestoreSnapshotEvidenceV1.from_dict(
                self._io.read_json(raw, name="Package snapshot evidence")
            )
            if (
                evidence.snapshot.receipt_id != snapshot_receipt_id
                or evidence.snapshot.store_id != self._store_id
                or raw != canonical_json_bytes(evidence.to_dict())
                or evidence.snapshot.entry_count > self._maximum_entries
                or evidence.snapshot.byte_count > self._maximum_bytes
            ):
                raise ValueError("Package snapshot evidence changed")
            self._verify_bundle(root, evidence)
            root.assert_visible()
            return evidence

    @contextmanager
    def _observe_bundle(
        self, root: _RootT, evidence: PackageOfflineRestoreSnapshotEvidenceV1
    ) -> Iterator[_BundleT]:
        with closing(
            self._io.open_bundle(root, evidence, maximum_depth=self._maximum_depth)
        ) as bundle:
            self._io.require_domains(bundle.payload_fd)
            yield bundle
            self._io.recheck_bundle(bundle, evidence, maximum_depth=self._maximum_depth)
            root.assert_visible()

    def read_regular_member(
        self,
        snapshot_receipt_id: str,
        *,
        domain: str,
        member_name: str,
        maximum_bytes: int = 2 * 1024 * 1024,
    ) -> bytes | None:
        """Read one bounded member from a fully verified immutable snapshot."""
        if domain not in PACKAGE_PRE_B_SNAPSHOT_DOMAINS:
            raise ValueError("Package snapshot domain is invalid")
        if self._exact_member_type and type(member_name) is not str:
            raise TypeError("Package snapshot member name is invalid")
        self._io.validate_member_name(member_name)
        limit = min(
            self._io.validate_limit(
                maximum_bytes, name="maximum snapshot member bytes"
            ),
            self._maximum_bytes,
        )
        evidence = self.snapshot(snapshot_receipt_id)
        if evidence is None:
            return None
        with closing(self._open_read_root()) as root:
            try:
                with self._observe_bundle(root, evidence) as bundle:
                    with closing_descriptor(
                        self._io.open_directory(bundle.payload_fd, domain)
                    ) as directory:
                        if self._io.entry_exists(directory, member_name):
                            value, _ = self._io.read_file(
                                directory, member_name, maximum_bytes=limit
                            )
                        else:
                            value = None
                return value
            except (OSError, ValueError) as exc:
                if not self._translate_member_errors:
                    raise
                raise PackageOfflineRestoreError(
                    "Authenticated Package snapshot member changed",
                    code="package_offline_restore_snapshot_invalid",
                    evidence_ref=evidence.evidence_id,
                ) from exc

    def list_domain_members(
        self, snapshot_receipt_id: str, *, domain: str
    ) -> tuple[str, ...] | None:
        """List immediate members after verifying the whole immutable tree."""
        if domain not in PACKAGE_PRE_B_SNAPSHOT_DOMAINS:
            raise ValueError("Package snapshot domain is invalid")
        evidence = self.snapshot(snapshot_receipt_id)
        if evidence is None:
            return None
        with (
            closing(self._open_read_root()) as root,
            self._observe_bundle(root, evidence) as bundle,
        ):
            prefix = domain + "/"
            return tuple(
                entry.logical_path[len(prefix) :]
                for entry in bundle.inspection.entries
                if entry.logical_path.startswith(prefix)
                and entry.logical_path.count("/") == 1
            )

    def _checked_index(
        self, root: _RootT, evidence: PackageOfflineRestoreSnapshotEvidenceV1
    ) -> tuple[str, bytes, bool]:
        self._verify_bundle(root, evidence)
        name = evidence.snapshot.receipt_id + _EVIDENCE_SUFFIX
        expected = canonical_json_bytes(evidence.to_dict())
        exists = self._io.entry_exists(root.descriptor, name)
        if exists:
            observed, _ = self._io.read_file(
                root.descriptor, name, maximum_bytes=_MAX_EVIDENCE_BYTES
            )
            if observed != expected:
                raise ValueError("Package snapshot evidence index changed")
        return name, expected, exists
