"""Rooted pre-B snapshot publication and authenticated evidence reads.

The Product supplies one private source for each required pre-B domain.
Whole-tree sources must be disjoint. Explicit top-level member selections may
share one directory only when their union covers it exactly; Product policy
still decides which state belongs to each domain. An optional Product-declared
legacy root name yields one pointer record from the verified Store identity.
"""

from __future__ import annotations

import os
import secrets
import stat
from collections.abc import Mapping
from contextlib import ExitStack
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from loushang.harness.journal import journal_file_lock
from loushang.harness.resources.packages.plugin_lifecycle._snapshot_evidence import (
    _build_snapshot_evidence,
    _EpochSnapshotEvidenceStore,
    _SnapshotReadIO,
    _SnapshotSourceSelection,
    _TreeEntry,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_snapshot_io import (
    DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_BYTES,
    DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_DEPTH,
    DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_ENTRIES,
    PACKAGE_POSIX_OFFLINE_RESTORE_STATE_MANIFEST_VERSION,
    _copy_tree,
    _directory_identity,
    _entry_exists,
    _fsync_tree,
    _inspect_tree,
    _open_directory_at,
    _paths_overlap,
    _pinned_roots_overlap,
    _PinnedRoot,
    _read_regular_file,
    _remove_owned_namespace,
    _rename_directory_noreplace,
    _revalidate_source,
    _strict_json_object,
    _supports_posix_rooted_io,
    _validate_entry_name,
    _validated_limit,
    _validated_root_path,
    _validated_snapshot_bundle,
    _ValidatedSnapshot,
    _write_new_file,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.plugin_lifecycle.snapshot_records import (
    PACKAGE_PRE_B_SNAPSHOT_DOMAINS,
    PackageOfflineRestoreSnapshotEvidenceV1,
)

_PAYLOAD_NAME = "payload"
_STATE_MANIFEST_NAME = "state-manifest.json"
_LOCK_NAME = ".epoch-snapshot.lock"
_LEGACY_ROOT_POINTER_NAME = "legacy-root-pointer.json"


@dataclass(frozen=True, slots=True)
class PackagePosixSnapshotSharedMemberV1:
    """Product-declared one physical member serving multiple logical domains."""

    source_root: Path
    member_name: str
    domains: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.source_root, Path) or type(self.member_name) is not str:
            raise TypeError("Package snapshot shared member is invalid")
        _validated_root_path(self.source_root, name="shared source")
        try:
            _validate_entry_name(self.member_name)
        except (OSError, UnicodeError) as exc:
            raise ValueError("Package snapshot shared member is invalid") from exc
        if (
            len(self.domains) < 2
            or self.domains != tuple(sorted(set(self.domains)))
            or not set(self.domains) <= set(PACKAGE_PRE_B_SNAPSHOT_DOMAINS)
        ):
            raise ValueError("Package snapshot shared member domains are invalid")


class PackagePosixEpochSnapshotEvidenceStore(
    _EpochSnapshotEvidenceStore[_PinnedRoot, _ValidatedSnapshot]
):
    """Read and verify durable pre-B evidence without opening old source roots."""

    _exact_member_type = True
    _translate_member_errors = True
    _io = _SnapshotReadIO(
        entry_exists=_entry_exists,
        read_file=_read_regular_file,
        read_json=_strict_json_object,
        open_directory=_open_directory_at,
        validate_member_name=_validate_entry_name,
        validate_limit=_validated_limit,
        open_bundle=_validated_snapshot_bundle,
        require_domains=lambda fd: _require_domains(fd),
        recheck_bundle=_revalidate_source,
    )

    def __init__(
        self,
        snapshot_authority_root: str | Path,
        *,
        store_id: str,
        maximum_entries: int = DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_ENTRIES,
        maximum_bytes: int = DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_BYTES,
        maximum_depth: int = DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_DEPTH,
    ) -> None:
        if os.name != "posix" or not _supports_posix_rooted_io():
            raise OSError("POSIX rooted snapshot publication is unavailable")
        if not isinstance(store_id, str) or not store_id:
            raise ValueError("Package snapshot store identity is required")
        self._snapshot_root = _validated_root_path(
            snapshot_authority_root, name="snapshot authority"
        )
        self._store_id = store_id
        self._maximum_entries = _validated_limit(
            maximum_entries, name="maximum snapshot entries"
        )
        self._maximum_bytes = _validated_limit(
            maximum_bytes, name="maximum snapshot bytes"
        )
        self._maximum_depth = _validated_limit(
            maximum_depth, name="maximum snapshot depth"
        )
        snapshot = _PinnedRoot.open(self._snapshot_root)
        try:
            self._snapshot_identities = snapshot.identities
        finally:
            snapshot.close()

    def _open_read_root(self) -> _PinnedRoot:
        return _PinnedRoot.open(
            self._snapshot_root, expected_identities=self._snapshot_identities
        )


class PackagePosixEpochSnapshotOwner(PackagePosixEpochSnapshotEvidenceStore):
    """Publish a complete, immutable, restore-compatible pre-B snapshot."""

    def __init__(
        self,
        snapshot_authority_root: str | Path,
        *,
        store_id: str,
        domain_roots: Mapping[str, str | Path],
        domain_members: Mapping[str, tuple[str, ...] | None] | None = None,
        shared_members: tuple[PackagePosixSnapshotSharedMemberV1, ...] = (),
        legacy_root_pointer_name: str | None = None,
        maximum_entries: int = DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_ENTRIES,
        maximum_bytes: int = DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_BYTES,
        maximum_depth: int = DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_DEPTH,
    ) -> None:
        super().__init__(
            snapshot_authority_root,
            store_id=store_id,
            maximum_entries=maximum_entries,
            maximum_bytes=maximum_bytes,
            maximum_depth=maximum_depth,
        )
        if set(domain_roots) != set(PACKAGE_PRE_B_SNAPSHOT_DOMAINS):
            raise ValueError("Package snapshot requires every pre-B domain")
        self._domain_roots = {
            domain: _validated_root_path(domain_roots[domain], name=domain)
            for domain in PACKAGE_PRE_B_SNAPSHOT_DOMAINS
        }
        if legacy_root_pointer_name is not None:
            if type(legacy_root_pointer_name) is not str:
                raise TypeError("Package snapshot legacy root name is invalid")
            try:
                _validate_entry_name(legacy_root_pointer_name)
            except (OSError, UnicodeError) as exc:
                raise ValueError(
                    "Package snapshot legacy root name is invalid"
                ) from exc
            if self._domain_roots["store_bytes"].name != legacy_root_pointer_name:
                raise ValueError("Package snapshot legacy root name does not match")
        self._legacy_root_pointer_name = legacy_root_pointer_name
        self._source_selection = _SnapshotSourceSelection(
            self._domain_roots,
            domain_members,
            shared_members,
            shared_member_type=PackagePosixSnapshotSharedMemberV1,
            validate_name=_validate_entry_name,
            translate_member_errors=True,
        )
        self._source_selection.require_disjoint(self._snapshot_root, _paths_overlap)
        snapshot = _PinnedRoot.open(
            self._snapshot_root, expected_identities=self._snapshot_identities
        )
        try:
            domain_identities = {}
            with ExitStack() as opened:
                sources: list[tuple[str, _PinnedRoot]] = []
                for domain, path in self._domain_roots.items():
                    source = _PinnedRoot.open(path)
                    opened.callback(source.close)
                    if _pinned_roots_overlap(source, snapshot):
                        raise ValueError("Package snapshot source overlaps authority")
                    if any(
                        _pinned_roots_overlap(source, prior)
                        and not self._source_selection.share_root(domain, prior_domain)
                        for prior_domain, prior in sources
                    ):
                        raise ValueError("Package snapshot domain roots overlap")
                    domain_identities[domain] = source.identities
                    sources.append((domain, source))
            self._domain_identities = domain_identities
        finally:
            snapshot.close()

    def capture(
        self,
        *,
        store_id: str,
        legacy_root_identity: str,
        quiescence_receipt_id: str,
    ) -> PackageEpochCutoverSnapshotReceiptV1:
        if store_id != self._store_id:
            raise ValueError("Package snapshot store changed")
        with journal_file_lock(
            self._snapshot_root / _LOCK_NAME, "exclusive", lock_suffix=""
        ):
            return self._capture_locked(
                legacy_root_identity=legacy_root_identity,
                quiescence_receipt_id=quiescence_receipt_id,
            )

    def _capture_locked(
        self,
        *,
        legacy_root_identity: str,
        quiescence_receipt_id: str,
    ) -> PackageEpochCutoverSnapshotReceiptV1:
        snapshot = _PinnedRoot.open(
            self._snapshot_root, expected_identities=self._snapshot_identities
        )
        sources: dict[str, _PinnedRoot] = {}
        stage_name = ".staging-" + secrets.token_hex(16)
        stage_identity = None
        published = False
        try:
            for domain, path in self._domain_roots.items():
                sources[domain] = _PinnedRoot.open(
                    path, expected_identities=self._domain_identities[domain]
                )
            self._source_selection.require_coverage(sources, os.listdir)
            if (
                _directory_identity(sources["store_bytes"].descriptor)
                != legacy_root_identity
            ):
                raise ValueError("Package snapshot legacy root changed")
            inspections = {
                domain: _inspect_tree(
                    source.descriptor,
                    maximum_entries=self._maximum_entries,
                    maximum_bytes=self._maximum_bytes,
                    maximum_depth=self._maximum_depth - 1,
                    top_level_names=self._source_selection.selected_names(domain),
                )
                for domain, source in sources.items()
            }
            self._source_selection.require_matching_aliases(inspections)
            pointer_contents = None
            if self._legacy_root_pointer_name is not None:
                if inspections["legacy_root_pointer"].entries:
                    raise ValueError("Package snapshot pointer source must be empty")
                pointer_contents = canonical_json_bytes(
                    {
                        "legacyRootIdentity": legacy_root_identity,
                        "legacyRootName": self._legacy_root_pointer_name,
                        "recordVersion": 1,
                        "storeId": self._store_id,
                    }
                )
            os.mkdir(stage_name, mode=0o700, dir_fd=snapshot.descriptor)
            stage_metadata = os.stat(
                stage_name,
                dir_fd=snapshot.descriptor,
                follow_symlinks=False,
            )
            stage_identity = stage_metadata.st_dev, stage_metadata.st_ino
            stage_fd = _open_directory_at(snapshot.descriptor, stage_name)
            try:
                opened_stage = os.fstat(stage_fd)
                if (opened_stage.st_dev, opened_stage.st_ino) != stage_identity:
                    raise OSError("Package snapshot staging identity changed")
                os.mkdir(_PAYLOAD_NAME, mode=0o700, dir_fd=stage_fd)
                payload_fd = _open_directory_at(stage_fd, _PAYLOAD_NAME)
                try:
                    for domain in PACKAGE_PRE_B_SNAPSHOT_DOMAINS:
                        source = sources[domain]
                        os.mkdir(domain, mode=0o700, dir_fd=payload_fd)
                        target_fd = _open_directory_at(payload_fd, domain)
                        try:
                            _copy_tree(
                                source.descriptor, target_fd, inspections[domain]
                            )
                            expected_entries = inspections[domain].entries
                            if (
                                domain == "legacy_root_pointer"
                                and pointer_contents is not None
                            ):
                                _write_new_file(
                                    target_fd,
                                    _LEGACY_ROOT_POINTER_NAME,
                                    pointer_contents,
                                )
                                expected_entries = (
                                    _TreeEntry(
                                        logical_path=_LEGACY_ROOT_POINTER_NAME,
                                        kind="file",
                                        mode=0o600,
                                        content_digest=sha256(
                                            pointer_contents
                                        ).hexdigest(),
                                        byte_count=len(pointer_contents),
                                    ),
                                )
                            copied_domain = _inspect_tree(
                                target_fd,
                                maximum_entries=self._maximum_entries,
                                maximum_bytes=self._maximum_bytes,
                                maximum_depth=self._maximum_depth - 1,
                            )
                            if copied_domain.entries != expected_entries:
                                raise OSError(
                                    "Package snapshot domain changed during copy"
                                )
                            os.fchmod(
                                target_fd,
                                stat.S_IMODE(os.fstat(source.descriptor).st_mode),
                            )
                            _fsync_tree(target_fd, copied_domain.entries)
                            os.fsync(target_fd)
                        finally:
                            os.close(target_fd)
                    copied = _inspect_tree(
                        payload_fd,
                        maximum_entries=self._maximum_entries,
                        maximum_bytes=self._maximum_bytes,
                        maximum_depth=self._maximum_depth,
                    )
                    _require_domains(payload_fd)
                    self._source_selection.require_coverage(sources, os.listdir)
                    for domain, source in sources.items():
                        source.assert_visible()
                        after = _inspect_tree(
                            source.descriptor,
                            maximum_entries=self._maximum_entries,
                            maximum_bytes=self._maximum_bytes,
                            maximum_depth=self._maximum_depth - 1,
                            top_level_names=self._source_selection.selected_names(domain),
                        )
                        if after.entries != inspections[domain].entries:
                            raise OSError("Package snapshot source changed during copy")
                    evidence, manifest_bytes = _build_snapshot_evidence(
                        copied,
                        identity_domain="loushang.package-posix-epoch-snapshot/v1",
                        manifest_version=PACKAGE_POSIX_OFFLINE_RESTORE_STATE_MANIFEST_VERSION,
                        store_id=self._store_id,
                        legacy_root_identity=legacy_root_identity,
                        quiescence_receipt_id=quiescence_receipt_id,
                    )
                    receipt = evidence.snapshot
                    _write_new_file(stage_fd, _STATE_MANIFEST_NAME, manifest_bytes)
                    _fsync_tree(payload_fd, copied.entries)
                    os.fsync(payload_fd)
                finally:
                    os.close(payload_fd)
                os.fsync(stage_fd)
            finally:
                os.close(stage_fd)
            snapshot.assert_visible()
            try:
                _rename_directory_noreplace(
                    snapshot.descriptor,
                    stage_name,
                    snapshot.descriptor,
                    receipt.snapshot_id,
                )
            except FileExistsError:
                # A crash after publishing the bundle but before indexing it
                # must permit exact retry, never replacement of that bundle.
                self._verify_and_index(snapshot, evidence)
                return receipt
            published = True
            os.fsync(snapshot.descriptor)
            self._verify_and_index(snapshot, evidence)
            return receipt
        finally:
            try:
                if stage_identity is not None and not published:
                    _remove_owned_namespace(
                        snapshot.descriptor,
                        stage_name,
                        expected_identity=stage_identity,
                    )
                    os.fsync(snapshot.descriptor)
            finally:
                for source in sources.values():
                    source.close()
                snapshot.close()

    def _verify_and_index(
        self,
        root: _PinnedRoot,
        evidence: PackageOfflineRestoreSnapshotEvidenceV1,
    ) -> None:
        name, expected, exists = self._checked_index(root, evidence)
        if not exists:
            temporary_name = ".index-staging-" + secrets.token_hex(16)
            _write_new_file(root.descriptor, temporary_name, expected)
            os.fsync(root.descriptor)
            _rename_directory_noreplace(
                root.descriptor, temporary_name, root.descriptor, name
            )
        os.fsync(root.descriptor)
        root.assert_visible()


def _require_domains(payload_fd: int) -> None:
    if set(os.listdir(payload_fd)) != set(PACKAGE_PRE_B_SNAPSHOT_DOMAINS):
        raise OSError("Package snapshot domain coverage changed")
    for domain in PACKAGE_PRE_B_SNAPSHOT_DOMAINS:
        child = _open_directory_at(payload_fd, domain)
        os.close(child)


__all__ = [
    "PackagePosixEpochSnapshotEvidenceStore",
    "PackagePosixEpochSnapshotOwner",
    "PackagePosixSnapshotSharedMemberV1",
]
