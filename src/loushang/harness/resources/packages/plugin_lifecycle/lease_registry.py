"""Durable Package epoch runtime leases paired with OS liveness locks."""

from __future__ import annotations

import errno
import json
import secrets
import sqlite3
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from threading import Lock
from typing import Literal, cast

from loushang.harness.journal import (
    DURABLE_LOCKED_JOURNAL,
    SORTED_UNICODE_JSONL_FORMAT,
    FunctionalJournalRecordCodec,
    JournalCodecError,
    JournalFileError,
    JsonlSnapshot,
    append_jsonl_record,
    decode_jsonl,
)
from loushang.harness.journal._lookup import (
    JournalIndex,
    decode_index_record,
    journal_index,
    update_index,
)
from loushang.harness.journal._rooted_io import RootedFile, RootedFileIO, _version
from loushang.harness.journal._terminal import (
    remember_idle_revision,
    verified_idle_revision,
)
from loushang.harness.journal.jsonl import encode_jsonl_record
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochFenceJournal,
    PackageEpochLeaseSnapshotV1,
    PackageEpochRuntimeAdmissionRequestV1,
    PackageEpochRuntimeLeaseV1,
    _request_matches_fence,
)

LeaseEventKind = Literal["registered", "released", "orphan_repaired"]


class PackageEpochRuntimeLeaseRegistryError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class PackageEpochRuntimeQuiescenceV1:
    """Complete runtime set retained under the registry's exclusive epoch lock."""

    store_id: str
    owner_revision: int
    active_runtime_lease_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.store_id, str) or not self.store_id:
            raise ValueError("Package runtime quiescence store is invalid")
        if type(self.owner_revision) is not int or self.owner_revision < 1:
            raise ValueError("Package runtime quiescence revision is invalid")
        ids = self.active_runtime_lease_ids
        if (
            type(ids) is not tuple
            or ids != tuple(sorted(set(ids)))
            or any(
                type(lease_id) is not str
                or len(lease_id) != 64
                or any(char not in "0123456789abcdef" for char in lease_id)
                for lease_id in ids
            )
        ):
            raise ValueError("Package runtime quiescence leases are invalid")


@dataclass(frozen=True, slots=True)
class PackageEpochRuntimeLeaseRecordV1:
    record_revision: int
    store_id: str
    kind: LeaseEventKind
    lease: PackageEpochRuntimeLeaseV1
    record_version: int = 1

    def __post_init__(self) -> None:
        if type(self.record_revision) is not int or self.record_revision < 1:
            raise ValueError("Package runtime lease revision is invalid")
        if not isinstance(self.store_id, str) or not self.store_id:
            raise ValueError("Package runtime lease store is invalid")
        if self.kind not in {"registered", "released", "orphan_repaired"}:
            raise ValueError("Package runtime lease event is invalid")
        if not isinstance(self.lease, PackageEpochRuntimeLeaseV1):
            raise TypeError("Package runtime lease event requires an exact lease")
        if self.record_version != 1:
            raise ValueError("Unsupported Package runtime lease event")

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "lease": self.lease.to_dict(),
            "recordRevision": self.record_revision,
            "recordVersion": self.record_version,
            "storeId": self.store_id,
        }

    @classmethod
    def from_dict(cls, value: object) -> PackageEpochRuntimeLeaseRecordV1:
        if not isinstance(value, dict) or set(value) != {
            "kind",
            "lease",
            "recordRevision",
            "recordVersion",
            "storeId",
        }:
            raise ValueError("Package runtime lease record has an invalid schema")
        if (
            type(value["recordRevision"]) is not int
            or type(value["recordVersion"]) is not int
            or not isinstance(value["kind"], str)
            or not isinstance(value["storeId"], str)
        ):
            raise TypeError("Package runtime lease record has invalid fields")
        return cls(
            record_revision=cast(int, value["recordRevision"]),
            store_id=cast(str, value["storeId"]),
            kind=cast(LeaseEventKind, value["kind"]),
            lease=PackageEpochRuntimeLeaseV1.from_dict(value["lease"]),
            record_version=cast(int, value["recordVersion"]),
        )


def _decode_record(value: object) -> PackageEpochRuntimeLeaseRecordV1:
    try:
        return PackageEpochRuntimeLeaseRecordV1.from_dict(value)
    except (TypeError, ValueError) as exc:
        raise JournalCodecError(
            "Package runtime lease record is invalid",
            code="invalid_package_runtime_lease_record",
        ) from exc


_RECORD_CODEC = FunctionalJournalRecordCodec(
    encoder=lambda record: record.to_dict(), decoder=_decode_record
)


class PackageEpochRuntimeLeaseHandle:
    """Process-held liveness capability for one registered runtime lease."""

    def __init__(
        self,
        *,
        registry: PackageEpochRuntimeLeaseRegistry,
        lease: PackageEpochRuntimeLeaseV1,
        lock: AbstractContextManager[RootedFile],
    ) -> None:
        self.lease = lease
        self._registry = registry
        self._lock = lock
        self._released = False
        self._mutex = Lock()

    def release(self) -> None:
        with self._mutex:
            if not self._released:
                self._registry._release(self)

    def __enter__(self) -> PackageEpochRuntimeLeaseHandle:
        return self

    def __exit__(self, *_args: object) -> None:
        self.release()


class PackageEpochRuntimeLeaseRegistry:
    """Complete active lease snapshot under the Product cutover lock."""

    def __init__(
        self,
        *,
        path: Path,
        coordination_lock: Path,
        file_io: RootedFileIO,
        fences: PackageEpochFenceJournal,
        store_id: str,
        session_lookup: bool = False,
    ) -> None:
        if not isinstance(path, Path) or not path.is_absolute():
            raise ValueError("Package runtime lease journal must be absolute")
        if (
            not isinstance(coordination_lock, Path)
            or not coordination_lock.is_absolute()
        ):
            raise ValueError("Package coordination lock must be absolute")
        if ".." in path.parts or ".." in coordination_lock.parts:
            raise ValueError("Package runtime lease paths cannot traverse parents")
        if not isinstance(fences, PackageEpochFenceJournal):
            raise TypeError("Package epoch fence journal is required")
        if not isinstance(file_io, RootedFileIO) or file_io.root != path.parent:
            raise TypeError("Package runtime lease requires admitted rooted IO")
        if not isinstance(store_id, str) or not store_id:
            raise ValueError("Package runtime lease store is required")
        if path == coordination_lock or path.parent != coordination_lock.parent:
            raise ValueError("Package lease journal and coordination must share a root")
        if fences.path.parent != path.parent or fences.path in {
            path,
            coordination_lock,
        }:
            raise ValueError("Package epoch fence and runtime lease must share a root")
        self.path = path
        self.coordination_lock = coordination_lock
        self.fences = fences
        self.store_id = store_id
        self._io = file_io
        self._session_lookup = session_lookup
        # One exact registration can survive loss of the derived index. It
        # never proves the complete set or authorizes another registration.
        self._last_session: tuple[tuple[int, ...], PackageEpochRuntimeLeaseRecordV1] | None = None
        self._idle_domain = "posix-epoch-idle-v1:" + store_id
        self._schema = b"posix-epoch-active-v2:" + store_id.encode()
        self._durability = replace(DURABLE_LOCKED_JOURNAL, locking=False)

    def register(
        self, *, runtime_id: str, runtime_protocol_epoch: int
    ) -> PackageEpochRuntimeLeaseHandle:
        return self._register(
            runtime_id=runtime_id, runtime_protocol_epoch=runtime_protocol_epoch, session_only=False
        )

    def register_session(
        self, *, runtime_id: str, runtime_protocol_epoch: int
    ) -> PackageEpochRuntimeLeaseHandle:
        """Reserve one runtime ID without granting any management admission."""
        return self._register(
            runtime_id=runtime_id, runtime_protocol_epoch=runtime_protocol_epoch, session_only=True
        )

    def _register(
        self, *, runtime_id: str, runtime_protocol_epoch: int, session_only: bool
    ) -> PackageEpochRuntimeLeaseHandle:
        if not isinstance(runtime_id, str) or not runtime_id:
            raise ValueError("Package runtime identity is required")
        if type(runtime_protocol_epoch) is not int or runtime_protocol_epoch < 1:
            raise ValueError("Package runtime protocol epoch is invalid")
        with self._coordination("exclusive"), self._lookup() as index:
            fence = self.fences.current(self.store_id)
            if fence is None:
                raise self._error(
                    "Package Store has no current epoch fence", "package_epoch_unfenced"
                )
            if runtime_protocol_epoch < fence.minimum_runtime_protocol_epoch:
                raise self._error(
                    "Package runtime protocol is too old",
                    "package_runtime_protocol_unsupported",
                )
            revision, active, stamp = self._current_unlocked(
                index, runtime_id=runtime_id if session_only else None,
                epoch_key=f"{fence.epoch}:{fence.fenced_root_identity}",
            )
            # A compatibility replay may return every active lease. Only an
            # existing holder of this runtime ID can conflict with a new Session.
            # Keep the complete set for epoch validation and index rebuilding.
            contenders = (
                {key: lease for key, lease in active.items() if lease.runtime_id == runtime_id}
                if session_only else active
            )
            self._require_live(contenders)
            if any(
                lease.runtime_epoch != fence.epoch
                or lease.store_root_identity != fence.fenced_root_identity
                for lease in active.values()
            ):
                raise self._error(
                    "Package Store has mixed runtime epochs",
                    "package_epoch_leases_mixed",
                )
            if any(lease.runtime_id == runtime_id for lease in active.values()):
                raise self._error(
                    "Package runtime identity is already registered",
                    "package_epoch_lease_identity_conflict",
                )
            receipt_id = sha256(secrets.token_bytes(32)).hexdigest()
            lease = PackageEpochRuntimeLeaseV1.create(
                runtime_id=runtime_id,
                runtime_epoch=fence.epoch,
                store_root_identity=fence.fenced_root_identity,
                registration_receipt_id=receipt_id,
            )
            if index is not None or session_only:
                # Registration IDs are random. Never let a collision recycle a
                # previously issued lock, even after its active row is removed.
                try:
                    self._io.stat(self._lease_lock_path(lease.lease_id))
                except FileNotFoundError:
                    pass
                else:
                    raise self._error(
                        "Package runtime lease was reused", "package_epoch_lease_identity_conflict"
                    )
            lock = self._io.bind(self._lease_lock_path(lease.lease_id))
            rooted = lock.__enter__()
            try:
                rooted.acquire_lock(exclusive=True)
                if self.fences.current(self.store_id) != fence:
                    raise self._error(
                        "Package epoch advanced during registration",
                        "package_epoch_fence_stale",
                    )
                self._append_current_unlocked(
                    index, active, stamp,
                    PackageEpochRuntimeLeaseRecordV1(
                        record_revision=revision + 1,
                        store_id=self.store_id,
                        kind="registered",
                        lease=lease,
                    ),
                    remember_session=session_only,
                )
            except BaseException:
                lock.__exit__(None, None, None)
                raise
            return PackageEpochRuntimeLeaseHandle(registry=self, lease=lease, lock=lock)

    def session_revision(self, request: PackageEpochRuntimeAdmissionRequestV1) -> int:
        """Witness only this lease. Never issue a complete epoch snapshot here."""
        with self._coordination("shared"), self._lookup(existing_only=True) as index:
            fence = self.fences.current(self.store_id)
            if fence is None or not _request_matches_fence(request, fence):
                raise self._error("Package epoch changed", "package_epoch_fence_stale")
            revision, active, _, _ = self._own_lease_unlocked(index, request.lease_id)
            lease = active.get(request.lease_id)
            if (
                lease is None or lease.runtime_id != request.runtime_id
                or lease.runtime_epoch != request.runtime_epoch
                or lease.store_root_identity != request.store_root_identity
                or any(
                    item.runtime_epoch != fence.epoch
                    or item.store_root_identity != fence.fenced_root_identity
                    for item in active.values()
                )
            ):
                raise self._error("Package lease changed", "package_epoch_lease_stale")
            self._require_live({lease.lease_id: lease})
            if self.fences.current(self.store_id) != fence:
                raise self._error("Package epoch changed", "package_epoch_fence_stale")
            return revision

    def snapshot(self, *, store_id: str) -> PackageEpochLeaseSnapshotV1:
        if store_id != self.store_id:
            raise self._error(
                "Package runtime lease store changed",
                "package_epoch_lease_store_changed",
            )
        with self._coordination("shared"), self._lookup(existing_only=True) as index:
            revision, active, _ = self._current_unlocked(index)
            self._require_live(active)
            if not active:
                raise self._error(
                    "Package Store has no active runtime", "package_epoch_lease_absent"
                )
            return PackageEpochLeaseSnapshotV1.create(
                store_id=self.store_id,
                owner_revision=revision,
                active_leases=tuple(active.values()),
            )

    @contextmanager
    def exclusive_runtime_quiescence(
        self, *, store_id: str, read_only: bool = False
    ) -> Iterator[PackageEpochRuntimeQuiescenceV1]:
        """Keep the complete live set stable through a caller's cutover attempt.

        The cutover coordinator must additionally prove all pre-fence process
        registrations quiescent before it can construct a final receipt.
        """

        if store_id != self.store_id:
            raise self._error(
                "Package runtime lease store changed",
                "package_epoch_lease_store_changed",
            )
        with self._coordination("exclusive", create=not read_only):
            records, active = self._load_unlocked()
            self._require_live(active)
            yield PackageEpochRuntimeQuiescenceV1(
                store_id=self.store_id,
                owner_revision=len(records) + 1,
                active_runtime_lease_ids=tuple(sorted(active)),
            )

    def repair_orphan(
        self, lease_id: str, *, require_exclusive_active: bool = False
    ) -> None:
        if type(require_exclusive_active) is not bool:
            raise TypeError("Package orphan exclusivity must be explicit")
        with self._coordination("exclusive"):
            stamp = self._rooted_stamp() if self._session_lookup else None
            records, active = self._load_unlocked()
            lease = active.get(lease_id)
            if lease is None:
                raise self._error(
                    "Package runtime lease is not active", "package_epoch_lease_absent"
                )
            if require_exclusive_active and set(active) != {lease_id}:
                raise self._error(
                    "Other Package runtimes remain active",
                    "package_epoch_lease_other_runtime_active",
                )
            try:
                with self._io.bind(self._lease_lock_path(lease_id)) as rooted:
                    observed = rooted.stat()
                    try:
                        rooted.acquire_lock(
                            exclusive=True,
                            create=False,
                            expected_identity=(observed.st_dev, observed.st_ino),
                        )
                    except OSError as exc:
                        if exc.errno in {errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES}:
                            raise self._error(
                                "Package runtime lease remains live",
                                "package_epoch_lease_live",
                            ) from exc
                        raise
                    with self._lookup() as index:
                        # The rooted history and the re-acquired OS lock are
                        # authoritative, even when a sealed index is available.
                        if index is not None:
                            index.current = False
                        self._append_current_unlocked(
                            index, active, stamp,
                            PackageEpochRuntimeLeaseRecordV1(
                                record_revision=len(records) + 1,
                                store_id=self.store_id,
                                kind="orphan_repaired",
                                lease=lease,
                            ),
                        )
            except OSError as exc:
                raise self._error(
                    "Package runtime lease liveness is unknown",
                    "package_epoch_lease_liveness_unknown",
                ) from exc

    def review_orphans(
        self, *, store_id: str
    ) -> tuple[PackageEpochRuntimeLeaseV1, ...]:
        """Report exact leases whose process-held locks have gone away.

        The review has no cleanup effect. ``repair_orphan`` must repeat the
        liveness check under exclusive coordination before changing history.
        """

        if store_id != self.store_id:
            raise self._error(
                "Package runtime lease store changed",
                "package_epoch_lease_store_changed",
            )
        with self._coordination("shared"):
            _, active = self._load_unlocked()
            orphans: list[PackageEpochRuntimeLeaseV1] = []
            for lease_id, lease in sorted(active.items()):
                try:
                    with self._io.bind(self._lease_lock_path(lease_id)) as rooted:
                        observed = rooted.stat()
                        try:
                            rooted.acquire_lock(
                                exclusive=True,
                                create=False,
                                expected_identity=(observed.st_dev, observed.st_ino),
                            )
                        except OSError as exc:
                            if exc.errno in {
                                errno.EAGAIN,
                                errno.EWOULDBLOCK,
                                errno.EACCES,
                            }:
                                continue
                            raise
                        orphans.append(lease)
                except OSError as exc:
                    raise self._error(
                        "Package runtime lease liveness is unknown",
                        "package_epoch_lease_liveness_unknown",
                    ) from exc
            return tuple(orphans)

    def repaired_orphan_for_runtime(
        self, *, store_id: str, runtime_id: str
    ) -> tuple[int, PackageEpochRuntimeLeaseV1] | None:
        """Read an exact terminal orphan repair with its owner revision.

        A Product must compare the revision with a later exclusive quiescence
        receipt before using this read as cleanup evidence. This method does
        not repair a lease or treat an ordinary release as an orphan repair.
        """

        if store_id != self.store_id:
            raise self._error(
                "Package runtime lease store changed",
                "package_epoch_lease_store_changed",
            )
        if type(runtime_id) is not str or not runtime_id:
            raise ValueError("Package runtime identity is required")
        with self._coordination("shared", create=False):
            records, active = self._load_unlocked()
            matching = tuple(
                item for item in records if item.lease.runtime_id == runtime_id
            )
            if (
                len(matching) != 2
                or matching[0].kind != "registered"
                or matching[1].kind != "orphan_repaired"
                or matching[0].lease != matching[1].lease
                or matching[0].lease.lease_id in active
            ):
                return None
            return len(records) + 1, matching[0].lease

    def _own_lease_unlocked(
        self, index: JournalIndex | None, lease_id: str
    ) -> tuple[
        int, dict[str, PackageEpochRuntimeLeaseV1], tuple[int, ...] | None, JournalIndex | None
    ]:
        last = self._last_session
        if last is not None and (index is None or not index.current):
            stamp, record = last
            if record.lease.lease_id == lease_id and self._rooted_stamp() == stamp:
                # Never rebuild a stale projection from this one-row witness.
                return record.record_revision, {lease_id: record.lease}, stamp, None
        return (*self._current_unlocked(index, lease_id), index)

    def _release(self, handle: PackageEpochRuntimeLeaseHandle) -> None:
        with self._coordination("exclusive"), self._lookup() as index:
            revision, active, stamp, index = self._own_lease_unlocked(index, handle.lease.lease_id)
            if active.get(handle.lease.lease_id) != handle.lease:
                raise self._error(
                    "Package runtime lease changed", "package_epoch_lease_stale"
                )
            self._append_current_unlocked(
                index, active, stamp,
                PackageEpochRuntimeLeaseRecordV1(
                    record_revision=revision + 1,
                    store_id=self.store_id,
                    kind="released",
                    lease=handle.lease,
                )
            )
            try:
                handle._lock.__exit__(None, None, None)
            finally:
                handle._released = True

    @contextmanager
    def _lookup(self, *, existing_only: bool = False) -> Iterator[JournalIndex | None]:
        # No projections in the control root. Quiescence, GC and orphan
        # proofs continue to use the original rooted journal directly.
        if not self._session_lookup:
            yield None
            return
        with journal_index(
            self.path, schema=self._schema, admission=True, existing_only=existing_only
        ) as index:
            yield index

    def _rooted_stamp(self) -> tuple[int, ...]:
        try:
            return _version(self._io.stat(self.path))
        except FileNotFoundError:
            return ()
        except OSError as exc:
            raise self._error(
                "Package runtime lease journal is unsafe",
                "package_epoch_lease_journal_corrupt",
            ) from exc

    def _current_unlocked(
        self, index: JournalIndex | None, lease_id: str | None = None,
        *, runtime_id: str | None = None, epoch_key: str | None = None,
    ) -> tuple[int, dict[str, PackageEpochRuntimeLeaseV1], tuple[int, ...] | None]:
        """Use the full active set for V1, or resolve one exact Session identity."""
        stamp = self._rooted_stamp() if self._session_lookup else None
        if index is not None and index.current and stamp and stamp == index.source_identity:
            try:
                if runtime_id is not None:
                    epochs = index.get("epoch", "")
                    if epochs and epochs != [epoch_key]:
                        raise self._error(
                            "Package Store has mixed runtime epochs", "package_epoch_leases_mixed"
                        )
                    matches = index.get("runtime", runtime_id)
                    if not matches:
                        return index.revision, {}, stamp
                    lease_id, = matches
                query = "SELECT key,payload FROM entries WHERE kind='active'"
                rows = (
                    index.db.execute(query)
                    if lease_id is None
                    else index.db.execute(query + " AND key=?", (lease_id,))
                )
                leases = {
                    key: PackageEpochRuntimeLeaseV1.from_dict(decode_index_record(payload))
                    for key, payload in rows
                }
                if runtime_id is not None and (
                    lease_id is None or not leases or leases[lease_id].runtime_id != runtime_id
                ):
                    raise ValueError("Lease lookup changed")
                if all(key == item.lease_id for key, item in leases.items()):
                    return index.revision, leases, stamp
            except (TypeError, ValueError, sqlite3.Error):
                pass
        if index is not None:
            # Never apply a delta to an unverified or differently rooted table.
            index.current = False
        if runtime_id is not None and stamp:
            # Never use an idle proof for management, GC or orphan recovery.
            revision = verified_idle_revision(self.path, self._idle_domain, stamp)
            if revision is not None and stamp == self._rooted_stamp():
                return revision, {}, stamp
        records, active = self._load_unlocked()
        return len(records), active, stamp

    def _append_current_unlocked(
        self,
        index: JournalIndex | None,
        active: dict[str, PackageEpochRuntimeLeaseV1],
        stamp: tuple[int, ...] | None,
        record: PackageEpochRuntimeLeaseRecordV1,
        *,
        remember_session: bool = False,
    ) -> None:
        if stamp is not None and stamp != self._rooted_stamp():
            raise self._error("Package lease journal changed", "package_epoch_lease_stale")
        self._append_unlocked(record)
        self._last_session = None
        if stamp is None or (index is None and not remember_session):
            return
        try:
            after = self._rooted_stamp()
        except PackageEpochRuntimeLeaseRegistryError:
            return  # The append committed, but cannot be used as a checkpoint.
        size = len(encode_jsonl_record(
            record, record_codec=_RECORD_CODEC, format_profile=SORTED_UNICODE_JSONL_FORMAT
        ))
        if not after or (stamp and after[:2] != stamp[:2]) or (
            after[2] != (stamp[2] if stamp else 0) + size
        ):
            return
        if remember_session and record.kind == "registered":
            self._last_session = after, record

        def advance(target: JournalIndex) -> None:
            def add(lease: PackageEpochRuntimeLeaseV1) -> None:
                target.put("active", lease.lease_id, json.dumps(lease.to_dict()))
                target.put("runtime", lease.runtime_id, lease.lease_id)

            # Registration only extends a homogeneous epoch. On rebuild, never
            # publish a mixed set or duplicate runtime aliases as a valid head.
            if not target.current:
                for lease in active.values():
                    if (lease.runtime_epoch, lease.store_root_identity) != (
                        record.lease.runtime_epoch, record.lease.store_root_identity
                    ):
                        raise OSError("Mixed Package epochs")
                    add(lease)
            if record.kind == "registered":
                add(record.lease)
            else:
                target.remove("active", record.lease.lease_id, 0)
                target.remove("runtime", record.lease.runtime_id, 0)
            target.remove("epoch", "", 0)
            if target.db.execute("SELECT 1 FROM entries WHERE kind='active' LIMIT 1").fetchone():
                target.put("epoch", "", f"{record.lease.runtime_epoch}:{record.lease.store_root_identity}")
            else:
                remember_idle_revision(self.path, self._idle_domain, after, record.record_revision)
            target.checkpoint(record.record_revision, expected_identities=(after,))

        update_index(index, advance)

    def _load_unlocked(
        self,
    ) -> tuple[
        tuple[PackageEpochRuntimeLeaseRecordV1, ...],
        dict[str, PackageEpochRuntimeLeaseV1],
    ]:
        try:
            raw = self._io.read_bytes(self.path).decode("utf-8")
        except FileNotFoundError:
            return (), {}
        except (OSError, UnicodeError) as exc:
            raise self._error(
                "Package runtime lease journal is unsafe",
                "package_epoch_lease_journal_corrupt",
            ) from exc
        try:
            _assert_no_duplicate_keys(raw)
            loaded: JsonlSnapshot[None, PackageEpochRuntimeLeaseRecordV1] = (
                decode_jsonl(
                    raw,
                    target=self.path,
                    record_codec=_RECORD_CODEC,
                )
            )
            records = loaded.records
        except (JournalFileError, OSError, UnicodeError, ValueError) as exc:
            raise self._error(
                "Package runtime lease journal is corrupt",
                "package_epoch_lease_journal_corrupt",
            ) from exc
        active: dict[str, PackageEpochRuntimeLeaseV1] = {}
        seen: set[str] = set()
        for revision, record in enumerate(records, start=1):
            lease_id = record.lease.lease_id
            if record.record_revision != revision or record.store_id != self.store_id:
                raise self._error(
                    "Package runtime lease history changed",
                    "package_epoch_lease_journal_corrupt",
                )
            if record.kind == "registered":
                if lease_id in seen:
                    raise self._error(
                        "Package runtime lease was reused",
                        "package_epoch_lease_journal_corrupt",
                    )
                active[lease_id] = record.lease
                seen.add(lease_id)
            elif active.get(lease_id) != record.lease:
                raise self._error(
                    "Package runtime lease release changed",
                    "package_epoch_lease_journal_corrupt",
                )
            else:
                del active[lease_id]
        return records, active

    def _require_live(self, active: dict[str, PackageEpochRuntimeLeaseV1]) -> None:
        for lease_id in active:
            try:
                with self._io.bind(self._lease_lock_path(lease_id)) as rooted:
                    observed = rooted.stat()
                    try:
                        rooted.acquire_lock(
                            exclusive=True,
                            create=False,
                            expected_identity=(observed.st_dev, observed.st_ino),
                        )
                    except OSError as exc:
                        if exc.errno in {errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES}:
                            continue
                        raise
                    raise self._error(
                        "Package runtime lease is orphaned",
                        "package_epoch_lease_orphaned",
                    )
            except OSError as exc:
                raise self._error(
                    "Package runtime lease liveness is unknown",
                    "package_epoch_lease_liveness_unknown",
                ) from exc

    def _append_unlocked(self, record: PackageEpochRuntimeLeaseRecordV1) -> None:
        try:
            append_jsonl_record(
                self.path,
                record,
                record_codec=_RECORD_CODEC,
                format_profile=SORTED_UNICODE_JSONL_FORMAT,
                durability=self._durability,
                file_io=self._io,
            )
        except (JournalFileError, OSError) as exc:
            raise self._error(
                "Package runtime lease append failed",
                "package_epoch_lease_journal_corrupt",
            ) from exc

    def _lease_lock_path(self, lease_id: str) -> Path:
        if len(lease_id) != 64 or any(c not in "0123456789abcdef" for c in lease_id):
            raise ValueError("Package runtime lease identity is invalid")
        return self.path.with_name(f"{self.path.name}.{lease_id}.lease")

    @contextmanager
    def _coordination(
        self, mode: Literal["shared", "exclusive"], *, create: bool = True
    ) -> Iterator[None]:
        with self._io.bind(self.coordination_lock) as rooted:
            try:
                rooted.acquire_lock(
                    exclusive=mode == "exclusive", suffix=".lock", create=create
                )
            except OSError as exc:
                if exc.errno in {errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES}:
                    raise self._error(
                        "Package epoch coordination lock is busy",
                        "package_epoch_lease_busy",
                    ) from exc
                raise
            yield

    @staticmethod
    def _error(message: str, code: str) -> PackageEpochRuntimeLeaseRegistryError:
        return PackageEpochRuntimeLeaseRegistryError(message, code=code)


def _assert_no_duplicate_keys(raw: str) -> None:
    def decode(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate Package runtime lease JSON key")
            result[key] = value
        return result

    for line in raw.splitlines():
        if line.strip():
            json.loads(line, object_pairs_hook=decode)


__all__ = [
    "PackageEpochRuntimeLeaseHandle",
    "PackageEpochRuntimeLeaseRecordV1",
    "PackageEpochRuntimeLeaseRegistry",
    "PackageEpochRuntimeLeaseRegistryError",
    "PackageEpochRuntimeQuiescenceV1",
]
