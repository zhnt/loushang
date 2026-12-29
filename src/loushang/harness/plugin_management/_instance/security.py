"""Generic durable security-acceptance authority for Plugin Instances."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, ClassVar, Self, cast

from loushang.harness.journal import (
    DURABLE_LOCKED_JOURNAL,
    SORTED_UNICODE_JSONL_FORMAT,
    FunctionalJournalRecordCodec,
    JournalCodecError,
    JournalFileError,
    JournalLoadPolicy,
    JournalRecordCodec,
    JsonlSnapshot,
    append_jsonl_record,
    journal_file_lock,
    load_jsonl,
)
from loushang.harness.journal._lookup import (
    JournalIndex,
    journal_index,
    update_index,
)
from loushang.harness.plugin_management._instance.records import (
    PluginInstanceRevocationV1,
)
from loushang.harness.plugin_management._instance.runtime import (
    PluginInstanceRuntimeLedger,
    PluginInstanceRuntimeSnapshotV1,
    plugin_instance_security_acceptance_journal_path,
)
from loushang.harness.resources.plugins._strict_json import StrictPluginJsonCodec
from loushang.harness.resources.plugins.selection import (
    PluginInstanceRevisionRef,
)
from loushang.harness.sdk_surface import _restore_module_identities


class PluginInstanceSecurityRetirementJournalError(RuntimeError):
    """Fail-closed durable security-acceptance journal error."""

    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


@dataclass(frozen=True, slots=True)
class PluginInstanceSecurityRetirementAcceptanceV1:
    """Durable acceptance of one exact Plugin Instance revocation set."""

    journal_revision: int
    acceptance_id: str
    revocations: tuple[PluginInstanceRevocationV1, ...]
    record_version: int = 1

    def __post_init__(self) -> None:
        if (
            not isinstance(self.journal_revision, int)
            or isinstance(self.journal_revision, bool)
            or self.journal_revision <= 0
        ):
            raise ValueError("Plugin security acceptance revision must be positive")
        if self.record_version != 1:
            raise ValueError("Unsupported Plugin security acceptance version")
        validate_plugin_instance_revocations(self.revocations)
        if self.acceptance_id != plugin_instance_security_acceptance_id(
            self.revocations
        ):
            raise ValueError("Plugin security acceptance id does not match")

    def to_dict(self) -> dict[str, object]:
        return {
            "acceptanceId": self.acceptance_id,
            "journalRevision": self.journal_revision,
            "recordVersion": self.record_version,
            "revocations": [item.to_dict() for item in self.revocations],
        }

    @classmethod
    def from_dict(
        cls,
        value: object,
    ) -> PluginInstanceSecurityRetirementAcceptanceV1:
        try:
            if not isinstance(value, dict) or set(value) != {
                "acceptanceId",
                "journalRevision",
                "recordVersion",
                "revocations",
            }:
                raise ValueError("Plugin security acceptance fields are invalid")
            revocations = value["revocations"]
            if not isinstance(revocations, list):
                raise TypeError("Plugin security revocations must be an array")
            return cls(
                journal_revision=cast(int, value["journalRevision"]),
                acceptance_id=cast(str, value["acceptanceId"]),
                revocations=tuple(
                    PluginInstanceRevocationV1.from_dict(item)
                    for item in revocations
                ),
                record_version=cast(int, value["recordVersion"]),
            )
        except JournalCodecError:
            raise
        except (TypeError, ValueError) as exc:
            raise JournalCodecError(
                str(exc),
                code="invalid_plugin_security_acceptance_record",
            ) from exc


PLUGIN_INSTANCE_SECURITY_RETIREMENT_ACCEPTANCE_CODEC = FunctionalJournalRecordCodec[
    PluginInstanceSecurityRetirementAcceptanceV1
](
    encoder=PluginInstanceSecurityRetirementAcceptanceV1.to_dict,
    decoder=PluginInstanceSecurityRetirementAcceptanceV1.from_dict,
)


class PluginInstanceSecurityRetirementJournal:
    """Append-only barrier accepted before an Instance is poisoned."""

    _record_type: ClassVar[type[PluginInstanceSecurityRetirementAcceptanceV1]] = (
        PluginInstanceSecurityRetirementAcceptanceV1
    )
    _record_codec: ClassVar[JournalRecordCodec[Any]] = (
        PLUGIN_INSTANCE_SECURITY_RETIREMENT_ACCEPTANCE_CODEC
    )
    _error_type: ClassVar[type[PluginInstanceSecurityRetirementJournalError]] = (
        PluginInstanceSecurityRetirementJournalError
    )
    _recovery_invalid_code: ClassVar[str] = "plugin_security_recovery_invalid"
    _journal_corrupt_code: ClassVar[str] = (
        "plugin_security_acceptance_journal_corrupt"
    )
    _conflict_code: ClassVar[str] = "plugin_security_acceptance_conflict"

    def __init__(
        self, path: str | Path, *, load_policy: JournalLoadPolicy | None = None
    ) -> None:
        self._path = Path(path).resolve()
        self._unlocked_durability = replace(DURABLE_LOCKED_JOURNAL, locking=False)
        self._load_policy = load_policy or JournalLoadPolicy(partial_tail="repair")

    @classmethod
    def for_instance_runtime(
        cls,
        runtime_path: str | Path,
        *,
        load_policy: JournalLoadPolicy | None = None,
    ) -> Self:
        return cls(
            plugin_instance_security_acceptance_journal_path(runtime_path),
            load_policy=load_policy,
        )

    @property
    def path(self) -> Path:
        return self._path

    def _accept(
        self,
        revocations: tuple[PluginInstanceRevocationV1, ...],
    ) -> PluginInstanceSecurityRetirementAcceptanceV1:
        validate_plugin_instance_revocations(revocations)
        acceptance_id = plugin_instance_security_acceptance_id(revocations)
        with journal_file_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            records = self._load_unlocked()
            for record in records:
                if record.acceptance_id == acceptance_id:
                    if record.revocations != revocations:
                        raise self._conflict(
                            "Plugin security acceptance identity was reused"
                        )
                    return record
                if set(_revocation_refs(record.revocations)) & set(
                    _revocation_refs(revocations)
                ):
                    raise self._conflict(
                        "Plugin Instance revision has another security acceptance"
                    )
            record = self._record_type(
                journal_revision=len(records) + 1,
                acceptance_id=acceptance_id,
                revocations=revocations,
            )
            with journal_index(self._path, admission=True) as index:
                append_jsonl_record(
                    self._path,
                    record,
                    record_codec=self._record_codec,
                    format_profile=SORTED_UNICODE_JSONL_FORMAT,
                    durability=self._unlocked_durability,
                )

                def advance(target: JournalIndex) -> None:
                    # Only append to a verified predecessor. A previous failed
                    # projection must not make an older revocation disappear.
                    if target.current and target.revision == len(records):
                        for ref in _revocation_refs(record.revocations):
                            target.put("revoked", _revoked_key(ref), "")
                    else:
                        _replace_revocations(target, (*records, record))
                    target.checkpoint(record.journal_revision)

                update_index(index, advance)
            return record

    def records(
        self,
    ) -> tuple[PluginInstanceSecurityRetirementAcceptanceV1, ...]:
        with journal_file_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            return self._load_unlocked()

    def blocks_acquisition(self, refs: tuple[PluginInstanceRevisionRef, ...]) -> bool:
        """Called under the same management operation gate as durable acceptance."""

        return self._admission_state(refs, require_index=False)[0]

    def prepare_acceptance_index(self) -> int:
        """Prepare legacy security decisions during explicit offline import."""
        return self._admission_state((), require_index=True)[1]

    def _admission_state(
        self, refs: tuple[PluginInstanceRevisionRef, ...], *, require_index: bool
    ) -> tuple[bool, int]:
        with journal_file_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            if not self._path.exists():
                return False, 0
            with journal_index(self._path, admission=True) as index:
                if index is not None and index.current:
                    return (
                        any(
                            index.contains("revoked", _revoked_key(ref)) for ref in refs
                        ),
                        index.revision,
                    )
                records = self._load_unlocked()

                def rebuild(target: JournalIndex) -> None:
                    _replace_revocations(target, records)
                    target.checkpoint(len(records))

                update_index(index, rebuild)
                if require_index and (index is None or not index.current):
                    raise OSError("Security acceptance checkpoint unavailable")
                requested = set(refs)
                blocked = any(
                    item.instance_revision_ref in requested
                    for row in records
                    for item in row.revocations
                )
                return blocked, len(records)

    def accepted_instance_revision_refs(
        self,
    ) -> tuple[PluginInstanceRevisionRef, ...]:
        refs = {item.instance_revision_ref for item in self.accepted_revocations()}
        return tuple(sorted(refs, key=_instance_ref_sort_key))

    def accepted_revocations(self) -> tuple[PluginInstanceRevocationV1, ...]:
        return tuple(
            revocation
            for record in self.records()
            for revocation in record.revocations
        )

    def reconcile(
        self,
        ledger: PluginInstanceRuntimeLedger,
    ) -> tuple[PluginInstanceRuntimeSnapshotV1, ...]:
        if not isinstance(ledger, PluginInstanceRuntimeLedger):
            raise TypeError("Plugin security recovery requires Instance ledger")
        revocations = self.accepted_revocations()
        if not revocations:
            return ()
        snapshots = ledger.apply_accepted_security_revocations(revocations)
        for revocation, snapshot in zip(revocations, snapshots, strict=True):
            if (
                snapshot.instance_revision_ref != revocation.instance_revision_ref
                or snapshot.installation_key != revocation.installation_key
                or snapshot.state not in {"REVOKING", "RETIRED"}
                or snapshot.revocation != revocation
            ):
                raise self._error_type(
                    "Recovered security revocation evidence is invalid.",
                    code=self._recovery_invalid_code,
                    path=self._path,
                )
        return snapshots

    def _load_unlocked(
        self,
    ) -> tuple[PluginInstanceSecurityRetirementAcceptanceV1, ...]:
        if not self._path.exists():
            return ()
        try:
            snapshot: JsonlSnapshot[
                None,
                PluginInstanceSecurityRetirementAcceptanceV1,
            ] = load_jsonl(
                self._path,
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
                raise ValueError("Plugin security revisions are not contiguous")
            return records
        except (JournalCodecError, JournalFileError, ValueError) as exc:
            raise self._error_type(
                "Plugin security acceptance journal is corrupt.",
                code=self._journal_corrupt_code,
                path=self._path,
            ) from exc

    def _conflict(
        self,
        message: str,
    ) -> PluginInstanceSecurityRetirementJournalError:
        return self._error_type(
            message,
            code=self._conflict_code,
            path=self._path,
        )


def validate_plugin_instance_revocations(
    revocations: tuple[PluginInstanceRevocationV1, ...],
) -> None:
    if not revocations or any(
        not isinstance(item, PluginInstanceRevocationV1) for item in revocations
    ):
        raise TypeError("Plugin security retirement requires revocations")
    refs = _revocation_refs(revocations)
    if len(refs) != len(set(refs)):
        raise ValueError("Plugin security retirement repeats an Instance revision")
    if refs != tuple(sorted(refs, key=_instance_ref_sort_key)):
        raise ValueError("Plugin security retirement set must be canonical")


def _revoked_key(ref: PluginInstanceRevisionRef) -> str:
    return json.dumps(ref.to_dict(), sort_keys=True)


def _replace_revocations(
    index: JournalIndex, records: tuple[PluginInstanceSecurityRetirementAcceptanceV1, ...]
) -> None:
    index.db.execute("DELETE FROM entries WHERE kind='revoked'")
    for ref in {item.instance_revision_ref for row in records for item in row.revocations}:
        index.put("revoked", _revoked_key(ref), "")


def _revocation_refs(
    revocations: tuple[PluginInstanceRevocationV1, ...],
) -> tuple[PluginInstanceRevisionRef, ...]:
    return tuple(item.instance_revision_ref for item in revocations)


def _instance_ref_sort_key(
    value: PluginInstanceRevisionRef,
) -> tuple[str, str, int]:
    return value.plugin_id, value.instance_id, value.revision


def plugin_instance_security_acceptance_id(
    revocations: tuple[PluginInstanceRevocationV1, ...],
) -> str:
    payload = StrictPluginJsonCodec.encode([item.to_dict() for item in revocations])
    # Preserve the deployed v1 digest namespace while moving its ownership out
    # of the Continuity adapter.
    return hashlib.sha256(
        b"loushang.continuity-security-acceptance/v1\0" + payload
    ).hexdigest()


__all__ = [
    "PLUGIN_INSTANCE_SECURITY_RETIREMENT_ACCEPTANCE_CODEC",
    "PluginInstanceSecurityRetirementAcceptanceV1",
    "PluginInstanceSecurityRetirementJournal",
    "PluginInstanceSecurityRetirementJournalError",
    "plugin_instance_security_acceptance_id",
    "validate_plugin_instance_revocations",
]


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.security_acceptance"
)
