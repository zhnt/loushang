"""Original exact-owner family evidence over the existing Journal."""

from __future__ import annotations

import json
import secrets
import sqlite3
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from pathlib import Path
from time import monotonic
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Generic,
    Literal,
    Protocol,
    Self,
    TypeVar,
    cast,
)

from loushang.harness.journal import (
    DURABLE_LOCKED_JOURNAL,
    SORTED_UNICODE_JSONL_FORMAT,
    JournalCodecError,
    JournalFileError,
    JournalLoadPolicy,
    JournalRecordCodec,
    JsonlSnapshot,
    append_jsonl_record,
    decode_jsonl,
    journal_file_lock,
    load_jsonl,
)
from loushang.harness.journal._lookup import (
    GrowthVerification,
    JournalIndex,
    JournalIndexRequired,
    _file_identity,
    complete_import,
    decode_index_record,
    journal_index,
    read_captured_record,
    update_index,
)
from loushang.harness.plugin_management.retirement_sets import (
    owner_retirement_target_id,
)
from loushang.harness.resources.plugins._strict_json import StrictPluginJsonCodec
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt

OwnerGenerationEventKind = Literal["prepared", "published", "retired"]


def owner_generation_event_payload(
    *,
    event_kind: OwnerGenerationEventKind,
    family_id: str,
    instance_revision_ref: PluginInstanceRevisionRef,
    receipts: tuple[OwnerGenerationRetirementReceipt, ...],
    outcome_reference: str,
) -> dict[str, object]:
    return {
        "eventKind": event_kind,
        "familyId": family_id,
        "instanceRevisionRef": instance_revision_ref.to_dict(),
        "outcomeReference": outcome_reference,
        "receipts": [item.to_dict() for item in receipts],
    }


def owner_generation_event_identity(
    *,
    digest_domain: bytes,
    event_kind: OwnerGenerationEventKind,
    family_id: str,
    instance_revision_ref: PluginInstanceRevisionRef,
    receipts: tuple[OwnerGenerationRetirementReceipt, ...],
    outcome_reference: str,
) -> str:
    payload = owner_generation_event_payload(
        event_kind=event_kind,
        family_id=family_id,
        instance_revision_ref=instance_revision_ref,
        receipts=receipts,
        outcome_reference=outcome_reference,
    )
    return sha256(digest_domain + StrictPluginJsonCodec.encode(payload)).hexdigest()


class _OwnerGenerationEvidenceEvent:
    """Canonical evidence record behavior for the product's nominal wire type."""

    __slots__ = ()

    if TYPE_CHECKING:
        _product_label: ClassVar[str]
        _event_digest_domain: ClassVar[bytes]
        _invalid_event_code: ClassVar[str]

        journal_revision: int
        event_id: str
        event_kind: OwnerGenerationEventKind
        family_id: str
        instance_revision_ref: PluginInstanceRevisionRef
        receipts: tuple[OwnerGenerationRetirementReceipt, ...]
        outcome_reference: str
        record_version: int

        def __init__(
            self,
            *,
            journal_revision: int,
            event_id: str,
            event_kind: OwnerGenerationEventKind,
            family_id: str,
            instance_revision_ref: PluginInstanceRevisionRef,
            receipts: tuple[OwnerGenerationRetirementReceipt, ...],
            outcome_reference: str,
            record_version: int = 1,
        ) -> None: ...

    def __post_init__(self) -> None:
        if (
            isinstance(self.journal_revision, bool)
            or not isinstance(self.journal_revision, int)
            or self.journal_revision < 1
        ):
            raise ValueError(
                f"{self._product_label} owner evidence revision must be positive"
            )
        if self.event_kind not in {"prepared", "published", "retired"}:
            raise ValueError(f"{self._product_label} owner evidence kind is invalid")
        for value, name in (
            (self.family_id, "family id"),
            (self.outcome_reference, "outcome reference"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"{self._product_label} owner evidence {name} must not be empty"
                )
        if not isinstance(self.instance_revision_ref, PluginInstanceRevisionRef):
            raise TypeError(
                f"{self._product_label} owner evidence Instance reference is invalid"
            )
        _validate_receipts(self.receipts, label=self._product_label)
        if self.record_version != 1:
            raise ValueError(
                f"Unsupported {self._product_label} owner evidence version"
            )
        if self.event_id != owner_generation_event_identity(
            digest_domain=self._event_digest_domain,
            event_kind=self.event_kind,
            family_id=self.family_id,
            instance_revision_ref=self.instance_revision_ref,
            receipts=self.receipts,
            outcome_reference=self.outcome_reference,
        ):
            raise ValueError(f"{self._product_label} owner evidence id does not match")

    @classmethod
    def create(
        cls,
        *,
        journal_revision: int,
        event_kind: OwnerGenerationEventKind,
        family_id: str,
        instance_revision_ref: PluginInstanceRevisionRef,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
        outcome_reference: str,
    ) -> Self:
        canonical = _canonical_receipts(receipts)
        return cls(
            journal_revision=journal_revision,
            event_id=owner_generation_event_identity(
                digest_domain=cls._event_digest_domain,
                event_kind=event_kind,
                family_id=family_id,
                instance_revision_ref=instance_revision_ref,
                receipts=canonical,
                outcome_reference=outcome_reference,
            ),
            event_kind=event_kind,
            family_id=family_id,
            instance_revision_ref=instance_revision_ref,
            receipts=canonical,
            outcome_reference=outcome_reference,
        )

    def to_dict(self) -> dict[str, object]:
        payload = owner_generation_event_payload(
            event_kind=self.event_kind,
            family_id=self.family_id,
            instance_revision_ref=self.instance_revision_ref,
            receipts=self.receipts,
            outcome_reference=self.outcome_reference,
        )
        payload.update(
            eventId=self.event_id,
            journalRevision=self.journal_revision,
            recordVersion=self.record_version,
        )
        return dict(sorted(payload.items()))

    @classmethod
    def from_dict(
        cls,
        value: object,
    ) -> Self:
        try:
            if not isinstance(value, dict) or set(value) != {
                "eventId",
                "eventKind",
                "familyId",
                "instanceRevisionRef",
                "journalRevision",
                "outcomeReference",
                "receipts",
                "recordVersion",
            }:
                raise ValueError(
                    f"{cls._product_label} owner evidence fields are invalid"
                )
            raw_receipts = value["receipts"]
            if not isinstance(raw_receipts, list):
                raise TypeError(
                    f"{cls._product_label} owner evidence receipts must be an array"
                )
            return cls(
                journal_revision=cast(int, value["journalRevision"]),
                event_id=cast(str, value["eventId"]),
                event_kind=cast(OwnerGenerationEventKind, value["eventKind"]),
                family_id=cast(str, value["familyId"]),
                instance_revision_ref=PluginInstanceRevisionRef.from_dict(
                    value["instanceRevisionRef"]
                ),
                receipts=tuple(
                    OwnerGenerationRetirementReceipt.from_dict(item)
                    for item in raw_receipts
                ),
                outcome_reference=cast(str, value["outcomeReference"]),
                record_version=cast(int, value["recordVersion"]),
            )
        except JournalCodecError:
            raise
        except (TypeError, ValueError) as exc:
            raise JournalCodecError(
                str(exc),
                code=cls._invalid_event_code,
            ) from exc


class _Family(Protocol):
    @property
    def family_id(self) -> str: ...
    @property
    def instance_revision_ref(self) -> PluginInstanceRevisionRef: ...
    @property
    def receipts(self) -> tuple[OwnerGenerationRetirementReceipt, ...]: ...
    @property
    def publication_state(self) -> OwnerGenerationEventKind: ...
    @property
    def retired(self) -> bool: ...
    @property
    def retirement_outcome_reference(self) -> str | None: ...
    def __init__(
        self,
        *,
        family_id: str,
        instance_revision_ref: PluginInstanceRevisionRef,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
        publication_state: OwnerGenerationEventKind,
        retirement_outcome_reference: str | None,
    ) -> None: ...


class _EvidenceErrorFactory(Protocol):
    def __call__(self, message: str, *, code: str, path: Path) -> RuntimeError: ...


EventT = TypeVar("EventT", bound=_OwnerGenerationEvidenceEvent)
FamilyT = TypeVar("FamilyT", bound=_Family)


@dataclass(frozen=True, slots=True)
class RetirementEvidencePage:
    """A verification checkpoint, never permission to retire or delete."""

    revision: int
    receipt_offset: int
    verified: int
    digest: str
    last_width: int
    complete: bool
    blocked_family: str | None
    processed: int
    payload_bytes: int


@dataclass(slots=True)
class _ProofCursor:
    revision: int = 0
    receipt_offset: int = 0
    verified: int = 0
    digest: str = sha256(b"owner-retirement-evidence-v1").hexdigest()

    last_width: int = 1

    def accept(self, event_id: str, receipt: OwnerGenerationRetirementReceipt) -> None:
        target_id = owner_retirement_target_id(
            owner_reference=receipt.owner_reference,
            owner_generation_reference=receipt.owner_generation_reference,
            retirement_handle=receipt.retirement_handle,
            contribution_ids=receipt.contribution_ids,
        )
        # The canonical event id binds family, instance, receipts and outcome.
        self.digest = sha256(
            bytes.fromhex(self.digest + event_id + target_id)
        ).hexdigest()
        self.verified += 1
        self.receipt_offset += 1

    def finish(self, revision: int) -> None:
        self.revision = revision
        self.last_width = self.receipt_offset
        self.receipt_offset = 0


def _proof_cursor(index: JournalIndex, ref: str) -> _ProofCursor:
    saved = index.get("proof-cursor", ref)
    if not saved:
        return _ProofCursor()
    row = decode_index_record(saved[0])
    revision, offset, verified, digest = (
        row[k] for k in ("revision", "receipt_offset", "verified", "digest")
    )
    width = row["last_width"]
    if (
        not isinstance(width, int)
        or width <= 0
        or not isinstance(revision, int)
        or not isinstance(offset, int)
        or not isinstance(verified, int)
        or not isinstance(digest, str)
        or min(revision, offset, verified) < 0
        or len(digest) != 64
    ):
        raise ValueError("Invalid retirement proof cursor")
    return _ProofCursor(revision, offset, verified, digest, width)


def _next_family(
    index: JournalIndex, ref: str, cursor: _ProofCursor
) -> tuple[int, str] | None:
    return index.db.execute(
        "SELECT rev,payload FROM entries WHERE kind='instance' AND key=? AND rev>? ORDER BY rev LIMIT 1",
        (ref, cursor.revision),
    ).fetchone()


@dataclass(frozen=True, slots=True)
class _ProofSource:
    revision: int
    family_id: str
    terminal: bytes | str | None


def _proof_sources(
    index: JournalIndex, ref: str, cursor: _ProofCursor, limit: int, budget: int
) -> list[_ProofSource]:
    # Terminal rows are immutable after validation. A NULL result represents
    # an unfinished generation, which must block this prefix.
    rows = index.db.execute(
        "SELECT i.rev, i.payload, CASE WHEN NOT EXISTS (SELECT 1 FROM entries "
        "WHERE kind='pending-owner' AND key=i.payload) THEN (SELECT payload FROM entries "
        "WHERE kind='family' AND key=i.payload ORDER BY rev DESC LIMIT 1) END "
        "FROM entries AS i WHERE i.kind='instance' AND i.key=? AND i.rev>? ORDER BY i.rev LIMIT ?",
        (ref, cursor.revision, limit),
    )
    sources = []
    for row in rows:
        source = _ProofSource(*row)
        sources.append(source)
        if source.terminal is None:
            break
        budget -= len(source.terminal)
        if budget <= 0:
            break
    return sources


class _OwnerGenerationEvidenceLedger(Generic[EventT, FamilyT]):
    """Append-only family binding from live publication to exact disposal."""

    _event_type: type[EventT]
    _family_type: type[FamilyT]
    _record_codec: JournalRecordCodec[EventT]
    _error_type: _EvidenceErrorFactory
    _error_code_prefix: str
    _product_label: str

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).resolve()
        self._unlocked_durability = replace(DURABLE_LOCKED_JOURNAL, locking=False)
        self._load_policy = JournalLoadPolicy(partial_tail="repair")

    def prepare(
        self,
        *,
        family_id: str,
        instance_revision_ref: PluginInstanceRevisionRef,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
        preparation_reference: str,
    ) -> FamilyT:
        """Write exact cleanup identities before any owner becomes effective."""

        return self._append_transition(
            event_kind="prepared",
            family_id=family_id,
            instance_revision_ref=instance_revision_ref,
            receipts=receipts,
            outcome_reference=preparation_reference,
        )

    def publish(
        self,
        *,
        family_id: str,
        instance_revision_ref: PluginInstanceRevisionRef,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
        publication_reference: str,
    ) -> FamilyT:
        return self._append_transition(
            event_kind="published",
            family_id=family_id,
            instance_revision_ref=instance_revision_ref,
            receipts=receipts,
            outcome_reference=publication_reference,
        )

    def retire(
        self,
        *,
        family_id: str,
        instance_revision_ref: PluginInstanceRevisionRef,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
        outcome_reference: str,
        blocking: bool = True,
    ) -> FamilyT:
        return self._append_transition(
            event_kind="retired",
            family_id=family_id,
            instance_revision_ref=instance_revision_ref,
            receipts=receipts,
            outcome_reference=outcome_reference,
            blocking=blocking,
        )

    @contextmanager
    def _read_owner_index(
        self, *, blocking: bool = True
    ) -> Iterator[tuple[bool, JournalIndex | None]]:
        """An absent owner journal needs neither an index nor a replay."""
        with journal_file_lock(
            self.path, "exclusive", lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            blocking=blocking,
        ):
            try:
                self.path.lstat()
            except FileNotFoundError:
                yield False, None
                return
            with journal_index(self.path) as index:
                yield True, index

    def family(self, family_id: str, *, blocking: bool = True) -> FamilyT | None:
        with self._read_owner_index(blocking=blocking) as (present, index):
            if not present:
                return None
            records, _ = self._family_records(index, family_id, blocking=blocking)
            return self._replay(records).get(family_id)

    def source_before_acquisition(self) -> tuple[int, ...] | None:
        """Only regular, private journal files can witness an unchanged prefix."""
        try:
            source = self.path.lstat()
        except FileNotFoundError:
            return ()
        if not stat.S_ISREG(source.st_mode) or source.st_nlink != 1:
            return None
        return _file_identity(source)

    def cleanup_pending(
        self, family_id: str, *,
        _fresh_owner_source: tuple[str, tuple[int, ...]] | None = None,
    ) -> bool:
        """Check the local generation under both publication and journal locks."""
        prior = (
            _fresh_owner_source[1]
            if _fresh_owner_source and _fresh_owner_source[0] == family_id
            else None
        )
        with journal_file_lock(
            self.path, "exclusive", lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            source = self.source_before_acquisition()
            if source == ():
                if prior:
                    raise self._corrupt("Previously observed owner journal is missing")
                return False
            # No valid generation can predate the first acquisition of its
            # family. Any later prepare changes the journal, even via an old
            # writer. Retried acquisitions and recovery never use this proof.
            if prior is not None and source == prior:
                return False
            with journal_index(self.path) as index:
                self._ensure_index(index)
                if index is not None and index.current:
                    return index.contains("pending-owner", family_id)
                family = self._replay(self._load_unlocked()).get(family_id)
                return family is not None and not family.retired

    def prepare_session_index(self) -> int:
        return complete_import(self._prepare_index_page)

    def prepare_index_page(self, *, budget_bytes: int = 262144) -> tuple[bool, int]:
        """Release the source lock between staging commits; revalidate on reentry."""
        return self._prepare_index_page(budget_bytes, None)

    def _prepare_index_page(
        self, budget_bytes: int, progress: GrowthVerification | None
    ) -> tuple[bool, int]:
        if budget_bytes <= 0:
            raise ValueError("Expected a positive import budget")
        with (
            journal_file_lock(
                self.path, "exclusive", lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix
            ),
            journal_index(self.path) as index,
        ):
            if index is not None and not index.current:
                if not index.resume_growth(budget_bytes, progress):
                    return False, index.revision
                update_index(
                    index, lambda target: self._stage_page(target, budget_bytes)
                )
            if index is None or (not index.current and not index.offset):
                raise OSError("Owner journal checkpoint unavailable")
            return index.current, index.revision

    def _index_event(
        self, index: JournalIndex, event: EventT, span: bytes | None = None
    ) -> None:
        if not index.contains("family", event.family_id):
            index.put("pending-owner", event.family_id, "")
            for receipt in event.receipts:
                key = json.dumps(_receipt_identity(receipt))
                if index.contains("receipt", key):
                    raise self._corrupt(
                        f"{self._product_label} owner generation belongs to multiple families"
                    )
                index.put("receipt", key, "")
            index.put(
                "instance",
                json.dumps(event.instance_revision_ref.to_dict(), sort_keys=True),
                event.family_id,
                event.journal_revision,
            )
        if event.event_kind == "retired":
            index.remove("pending-owner", event.family_id, 0)
        index.put(
            "family",
            event.family_id,
            span if span is not None else json.dumps(event.to_dict()),
            event.journal_revision,
        )

    def _indexed_records(
        self, index: JournalIndex, family_id: str
    ) -> tuple[EventT, ...]:
        return tuple(
            self._event_type.from_dict(decode_index_record(raw))
            for raw in index.get("family", family_id)
        )

    def _stage_page(self, index: JournalIndex, budget: int) -> None:
        try:
            page = index.source_page(
                budget, repair_tail=self._load_policy.partial_tail == "repair",
            )
            if page is None:
                # Nonstandard framing still uses the original repair reader.
                records = self._load_unlocked()
                self._replay(records)
                index.db.execute("DELETE FROM entries")
                for event in records:
                    self._index_event(index, event)
                index.checkpoint(len(records))
                return
            raw, offset = page
            snapshot: JsonlSnapshot[None, EventT] = decode_jsonl(
                raw,
                target=self.path,
                record_codec=self._record_codec,
                load_policy=JournalLoadPolicy(partial_tail="raise"),
            )
            revision = index.revision
            # Reuse already validated events within this bounded page.
            families: dict[str, tuple[EventT, ...]] = {}
            for event, span in zip(
                snapshot.records, index.record_spans(raw), strict=True
            ):
                revision += 1
                if event.journal_revision != revision:
                    raise ValueError("Owner journal revision is not contiguous")
                prior = families.get(event.family_id)
                if prior is None:
                    prior = self._indexed_records(index, event.family_id)
                history = (*prior, event)
                self._replay(history)
                families[event.family_id] = history
                self._index_event(index, event, span)
            index.checkpoint(revision, offset=offset)
        except (JournalCodecError, JournalFileError, ValueError) as exc:
            raise self._error_type(
                f"{self._product_label} owner generation evidence journal is corrupt",
                code=f"{self._error_code_prefix}_evidence_corrupt",
                path=self.path,
            ) from exc

    def _ensure_index(self, index: JournalIndex | None) -> None:
        if index is not None:
            index.resume_growth()
            while not index.current:
                update_index(index, lambda target: self._stage_page(target, 262144))
                if not index.offset:
                    break

    def _family_records(
        self,
        index: JournalIndex | None,
        family_id: str,
        *,
        blocking: bool,
    ) -> tuple[tuple[EventT, ...], int]:
        if not blocking and (index is None or not index.current):
            # A root may die before the first owner prepare. Under the same
            # journal lock a missing file needs no replay, even on a cold cache.
            try:
                self.path.lstat()
            except FileNotFoundError:
                return (), 0
            raise JournalIndexRequired(
                "Owner checkpoint unavailable, run --index-page before continuing"
            )
        self._ensure_index(index)
        if index is not None and index.current:
            return self._indexed_records(index, family_id), index.revision
        records = self._load_unlocked()
        return records, len(records)

    @contextmanager
    def _proof_index(self, *, blocking: bool = True) -> Iterator[JournalIndex]:
        with (
            journal_file_lock(
                self.path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=blocking,
            ),
            journal_index(self.path) as index,
        ):
            if index is None or not index.current:
                raise OSError("Owner checkpoint unavailable, run --index-page first")
            yield index

    def retirement_binding(
        self, instance_revision_ref: PluginInstanceRevisionRef,
    ) -> tuple[tuple[int, ...], str] | None:
        """Identify a closed family set across unrelated verified appends.

        A rebuilt projection loses the random generation. A new family for
        this exact revision advances the last preparation. Existing families
        must all be terminal before the caller may stage any outcomes.
        """
        try:
            with self._read_owner_index(blocking=False) as (_, index):
                if index is None or not index.current:
                    return None
                source = index.source_identity
                generation = index.get("retirement-generation", "")
                if not generation:
                    generation = [secrets.token_hex(32)]
                    index.put("retirement-generation", "", generation[0])
                    index.checkpoint(index.revision, expected_identities=(source,))
                ref = json.dumps(instance_revision_ref.to_dict(), sort_keys=True)
                last = index.db.execute(
                    "SELECT rev FROM entries WHERE kind='instance' AND key=? "
                    "ORDER BY rev DESC LIMIT 1", (ref,),
                ).fetchone()
                if last is None or not source or len(generation) != 1:
                    return None
                return source, json.dumps([str(self.path), generation[0], ref, last[0]])
        except (sqlite3.Error, OSError):
            return None

    def stage_retirement_page(
        self,
        instance_revision_ref: PluginInstanceRevisionRef,
        *,
        limit: int = 64,
        budget_bytes: int = 1048576,
        budget_ms: int = 1000,
        blocking: bool = True,
    ) -> RetirementEvidencePage:
        """Preflight terminal proofs. Only offline reconciliation seals a plan.

        A source family is an indivisible decode. Stop between receipts and
        never follow a page budget with an implicit cold journal rebuild.
        """
        if not 1 <= limit <= 1024 or min(budget_bytes, budget_ms) <= 0:
            raise ValueError("Invalid retirement proof budget")
        ref = json.dumps(instance_revision_ref.to_dict(), sort_keys=True)
        deadline = monotonic() + budget_ms / 1000
        with self._proof_index(blocking=blocking) as index:
            before = _proof_cursor(index, ref)
            # Avoid fetching an entire page of families for multi-receipt
            # owners. The observed width is a hint, not a correctness bound.
            width = before.last_width
            candidates = min(
                limit, (before.receipt_offset + limit + width - 1) // width
            )
            sources = _proof_sources(index, ref, before, candidates, budget_bytes)

        # Do not hold either foreground lock for source I/O, strict decoding,
        # hashing or construction of targets. Only committed retired events
        # can enter this batch. A raw pointer is never a grant of authority.
        cursor = replace(before)
        processed = payload_bytes = 0
        completed = []
        touched = 0
        for source in sources:
            if source.terminal is None:
                break
            touched += 1
            raw = read_captured_record(self.path, source.terminal)
            payload_bytes += len(raw.encode())
            event = self._event_type.from_dict(decode_index_record(raw))
            if (
                event.event_kind != "retired"
                or event.family_id != source.family_id
                or event.instance_revision_ref != instance_revision_ref
                or event.journal_revision <= source.revision
                or cursor.receipt_offset >= len(event.receipts)
            ):
                raise self._corrupt("Inconsistent indexed retirement family")
            while cursor.receipt_offset < len(event.receipts):
                cursor.accept(event.event_id, event.receipts[cursor.receipt_offset])
                processed += 1
                if (
                    processed >= limit
                    or payload_bytes >= budget_bytes
                    or monotonic() >= deadline
                ):
                    break
            if cursor.receipt_offset < len(event.receipts):
                break
            completed.append(source)
            cursor.finish(source.revision)
            if (
                processed >= limit
                or payload_bytes >= budget_bytes
                or monotonic() >= deadline
            ):
                break

        with self._proof_index(blocking=blocking) as index:
            # A competing verifier, repair or replacement may have moved
            # this prefix. Unrelated appends leave the exact prefix intact.
            if (
                _proof_cursor(index, ref) != before
                or _proof_sources(index, ref, before, touched, budget_bytes)
                != sources[:touched]
            ):
                raise self._conflict("Retirement proof prefix changed, retry page")
            if processed:
                for item in completed:
                    assert item.terminal is not None
                    index.put("proof-retired", ref, item.terminal, item.revision)
                index.remove("proof-cursor", ref, 0)
                index.put("proof-cursor", ref, json.dumps(asdict(cursor)))
                index.checkpoint(index.revision)
            row = _next_family(index, ref, cursor)
            return RetirementEvidencePage(
                **asdict(cursor),
                complete=row is None,
                blocked_family=row[1]
                if row and index.contains("pending-owner", row[1])
                else None,
                processed=processed,
                payload_bytes=payload_bytes,
            )

    def _verified_families(
        self,
        index: JournalIndex,
        ref: str,
        instance_revision_ref: PluginInstanceRevisionRef,
    ) -> dict[str, FamilyT] | None:
        """Consume only a complete current proof, checking every identity offline."""
        saved = _proof_cursor(index, ref)
        if (
            not saved.verified
            or saved.receipt_offset
            or _next_family(index, ref, saved)
        ):
            return None
        checked = _ProofCursor()
        families: dict[str, FamilyT] = {}
        originals = index.db.execute(
            "SELECT rev,payload FROM entries WHERE kind='instance' AND key=? ORDER BY rev",
            (ref,),
        )
        for (revision, family_id), raw in zip(
            originals, index.iter_records("proof-retired", ref), strict=True
        ):
            event = self._event_type.from_dict(decode_index_record(raw))
            if (
                event.family_id != family_id
                or event.instance_revision_ref != instance_revision_ref
                or event.event_kind != "retired"
            ):
                raise self._corrupt("Retirement proof does not match family")
            for receipt in event.receipts:
                checked.accept(event.event_id, receipt)
            checked.finish(revision)
            families[family_id] = self._family_type(
                family_id=family_id,
                instance_revision_ref=instance_revision_ref,
                receipts=event.receipts,
                publication_state="retired",
                retirement_outcome_reference=event.outcome_reference,
            )
        if checked != saved:
            raise self._corrupt("Retirement proof does not match verified prefix")
        return families

    def retired_receipts_for_instance(
        self,
        instance_revision_ref: PluginInstanceRevisionRef,
    ) -> tuple[OwnerGenerationRetirementReceipt, ...]:
        families = self.retired_families_for_instance(instance_revision_ref)
        return _canonical_receipts(
            tuple(receipt for item in families for receipt in item.receipts)
        )

    def retired_families_for_instance(
        self,
        instance_revision_ref: PluginInstanceRevisionRef,
    ) -> tuple[FamilyT, ...]:
        with self._read_owner_index() as (present, index):
            if not present:
                return ()
            self._ensure_index(index)
            if index is not None and index.current:
                ref = json.dumps(instance_revision_ref.to_dict(), sort_keys=True)
                verified = self._verified_families(index, ref, instance_revision_ref)
                if verified is not None:
                    return tuple(verified[key] for key in sorted(verified))
                families = {}
                for family_id in index.get("instance", ref):
                    item = self._replay(self._indexed_records(index, family_id)).get(
                        family_id
                    )
                    if (
                        item is None
                        or item.instance_revision_ref != instance_revision_ref
                    ):
                        raise self._corrupt(
                            "Inconsistent indexed owner retirement evidence"
                        )
                    families[family_id] = item
            else:
                families = self._replay(self._load_unlocked())
        matching = tuple(
            item
            for item in families.values()
            if item.instance_revision_ref == instance_revision_ref
        )
        pending = tuple(item.family_id for item in matching if not item.retired)
        if pending:
            raise self._error_type(
                f"{self._product_label} owner generations remain live",
                code=f"{self._error_code_prefix}_cleanup_pending",
                path=self.path,
            )
        return tuple(
            sorted(
                matching,
                key=lambda item: item.family_id,
            )
        )

    def _append_transition(
        self,
        *,
        event_kind: OwnerGenerationEventKind,
        family_id: str,
        instance_revision_ref: PluginInstanceRevisionRef,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
        outcome_reference: str,
        blocking: bool = True,
    ) -> FamilyT:
        canonical = _canonical_receipts(receipts)
        _validate_receipts(canonical, label=self._product_label)
        with (
            journal_file_lock(
                self.path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=blocking,
            ),
            journal_index(self.path) as index,
        ):
            records, revision = self._family_records(index, family_id, blocking=blocking)
            families = self._replay(records)
            existing = families.get(family_id)
            if existing is None:
                if event_kind == "retired":
                    raise self._conflict(
                        f"{self._product_label} owner retirement has no prepared generation"
                    )
                if event_kind == "published":
                    raise self._conflict(
                        f"{self._product_label} owner publication requires prepared generation"
                    )
                occupied = {
                    _receipt_identity(receipt): item.family_id
                    for item in families.values()
                    for receipt in item.receipts
                }
                if any(
                    identity in occupied
                    or (
                        index is not None
                        and index.current
                        and index.contains("receipt", json.dumps(identity))
                    )
                    for identity in map(_receipt_identity, canonical)
                ):
                    raise self._conflict(
                        f"{self._product_label} owner generation belongs to another Session family"
                    )
            else:
                if (
                    existing.instance_revision_ref != instance_revision_ref
                    or existing.receipts != canonical
                ):
                    raise self._conflict(
                        f"{self._product_label} Session family reused owner generation evidence"
                    )
                if event_kind == "prepared":
                    return existing
                if event_kind == "published" and existing.publication_state in {
                    "published",
                    "retired",
                }:
                    return existing
                if event_kind == "retired" and existing.retired:
                    return existing
            event = self._event_type.create(
                journal_revision=revision + 1,
                event_kind=event_kind,
                family_id=family_id,
                instance_revision_ref=instance_revision_ref,
                receipts=canonical,
                outcome_reference=outcome_reference,
            )
            append_jsonl_record(
                self.path,
                event,
                record_codec=self._record_codec,
                format_profile=SORTED_UNICODE_JSONL_FORMAT,
                durability=self._unlocked_durability,
            )

            def advance(target: JournalIndex) -> None:
                if target.current:
                    self._index_event(target, event, target.appended_span())
                    target.checkpoint(event.journal_revision)

            update_index(index, advance)
            return self._replay((*records, event))[family_id]

    def _load_unlocked(
        self,
    ) -> tuple[EventT, ...]:
        if not self.path.exists():
            return ()
        try:
            snapshot: JsonlSnapshot[
                None,
                EventT,
            ] = load_jsonl(
                self.path,
                record_codec=self._record_codec,
                format_profile=SORTED_UNICODE_JSONL_FORMAT,
                durability=self._unlocked_durability,
                load_policy=self._load_policy,
            )
            records = snapshot.records
            if any(
                item.journal_revision != index
                for index, item in enumerate(records, start=1)
            ):
                raise ValueError(
                    f"{self._product_label} owner evidence revisions are not contiguous"
                )
            return records
        except (JournalCodecError, JournalFileError, ValueError) as exc:
            raise self._error_type(
                f"{self._product_label} owner generation evidence journal is corrupt",
                code=f"{self._error_code_prefix}_evidence_corrupt",
                path=self.path,
            ) from exc

    def _replay(
        self,
        records: tuple[EventT, ...],
    ) -> dict[str, FamilyT]:
        families: dict[str, FamilyT] = {}
        receipt_owners: dict[
            tuple[str, str, str],
            str,
        ] = {}
        for event in records:
            existing = families.get(event.family_id)
            if event.event_kind in {"prepared", "published"} and existing is None:
                for receipt in event.receipts:
                    identity = _receipt_identity(receipt)
                    owner_family = receipt_owners.setdefault(identity, event.family_id)
                    if owner_family != event.family_id:
                        raise self._corrupt(
                            f"{self._product_label} owner generation belongs to multiple families"
                        )
                families[event.family_id] = self._family_type(
                    family_id=event.family_id,
                    instance_revision_ref=event.instance_revision_ref,
                    receipts=event.receipts,
                    publication_state=event.event_kind,
                    retirement_outcome_reference=None,
                )
                continue
            if event.event_kind == "prepared":
                raise self._corrupt(
                    f"{self._product_label} owner preparation repeats a family"
                )
            if event.event_kind == "published":
                if (
                    existing is None
                    or existing.publication_state != "prepared"
                    or existing.instance_revision_ref != event.instance_revision_ref
                    or existing.receipts != event.receipts
                ):
                    raise self._corrupt(
                        f"{self._product_label} owner publication contradicts its preparation"
                    )
                families[event.family_id] = self._family_type(
                    family_id=existing.family_id,
                    instance_revision_ref=existing.instance_revision_ref,
                    receipts=existing.receipts,
                    publication_state="published",
                    retirement_outcome_reference=None,
                )
                continue
            if (
                existing is None
                or existing.retired
                or existing.instance_revision_ref != event.instance_revision_ref
                or existing.receipts != event.receipts
            ):
                raise self._corrupt(
                    f"{self._product_label} owner retirement contradicts its publication"
                )
            families[event.family_id] = self._family_type(
                family_id=existing.family_id,
                instance_revision_ref=existing.instance_revision_ref,
                receipts=existing.receipts,
                publication_state="retired",
                retirement_outcome_reference=event.outcome_reference,
            )
        return families

    def _conflict(self, message: str) -> RuntimeError:
        return self._error_type(
            message,
            code=f"{self._error_code_prefix}_evidence_conflict",
            path=self.path,
        )

    def _corrupt(self, message: str) -> RuntimeError:
        return self._error_type(
            message,
            code=f"{self._error_code_prefix}_evidence_corrupt",
            path=self.path,
        )


def _canonical_receipts(
    receipts: tuple[OwnerGenerationRetirementReceipt, ...],
) -> tuple[OwnerGenerationRetirementReceipt, ...]:
    return tuple(
        sorted(
            receipts,
            key=lambda item: (
                item.owner_reference,
                item.owner_generation_reference,
                item.retirement_handle,
                item.contribution_ids,
            ),
        )
    )


def _receipt_identity(
    receipt: OwnerGenerationRetirementReceipt,
) -> tuple[str, str, str]:
    return (
        receipt.owner_reference,
        receipt.owner_generation_reference,
        receipt.retirement_handle,
    )


def _validate_receipts(
    receipts: tuple[OwnerGenerationRetirementReceipt, ...],
    *,
    label: str,
) -> None:
    if not receipts:
        raise ValueError(f"{label} owner generation receipts must not be empty")
    if receipts != _canonical_receipts(receipts) or any(
        not isinstance(item, OwnerGenerationRetirementReceipt) for item in receipts
    ):
        raise ValueError(f"{label} owner generation receipts must be canonical")
    generations = tuple(
        (item.owner_reference, item.owner_generation_reference) for item in receipts
    )
    handles = tuple(item.retirement_handle for item in receipts)
    if len(generations) != len(set(generations)) or len(handles) != len(set(handles)):
        raise ValueError(f"{label} owner generation receipts must be exact and unique")
