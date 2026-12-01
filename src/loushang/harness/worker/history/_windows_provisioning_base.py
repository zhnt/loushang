"""Source-bound Windows provisioning semantics over existing history records."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import ClassVar, Self, cast

from loushang.harness.journal import JournalCodecError
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordField,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.worker._windows_provisioning_journal import (
    WindowsWorkerProvisioningAttemptV1,
    WindowsWorkerProvisioningStateJournal,
    WindowsWorkerProvisioningStateJournalError,
    _canonical,
    _inventory_identity,
    _Record,
    windows_worker_provisioning_settlement_fingerprint,
)
from loushang.harness.worker.history._base_codec import _record_tuple_field
from loushang.harness.worker.history._windows_prepared import (
    _WindowsPreparedSourceMethods,
)
from loushang.harness.worker.history._windows_semantic_contracts import (
    _ATTEMPT,
    _DIGEST,
    _RecoveryFacts,
    _SourceFacts,
)

_PREFIX = "worker-native-provisioning-"


def _name(attempt_id: str) -> str:
    return f"{_PREFIX}{attempt_id}.jsonl"


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _WindowsProvisioningRetainedMethods:
    __slots__ = ()
    attempt_id: str
    identity: dict[str, object]
    cutoff_revision: int
    last_record: _Record
    phase_history: tuple[str, ...]
    witness_present_history: tuple[bool, ...]
    last_witness_state: str | None
    settlement_fingerprint: str | None

    def __post_init__(self) -> None:
        if (
            type(self.attempt_id) is not str
            or _ATTEMPT.fullmatch(self.attempt_id) is None
            or type(self.last_record) is not _Record
        ):
            raise ValueError(
                "Windows Worker native provisioning base attempt is invalid"
            )
        try:
            name = _name(self.attempt_id)
            identity = _inventory_identity(
                name, _canonical(self.last_record.to_dict()) + b"\n"
            )
            journal = WindowsWorkerProvisioningStateJournal(
                Path.cwd() / name, identity=identity
            )
            validated = journal._decode(self.last_record.to_dict())
            document = validated.document
            witness = document["witness"]
            witness_state = (
                None
                if witness is None
                else cast(str, cast(dict[str, object], witness)["state"])
            )
            fingerprint = (
                windows_worker_provisioning_settlement_fingerprint(document)
                if document["phase"] == "settled"
                else None
            )
        except (
            AttributeError,
            JournalCodecError,
            KeyError,
            TypeError,
            ValueError,
            WindowsWorkerProvisioningStateJournalError,
        ) as exc:
            raise ValueError(
                "Windows Worker native provisioning base attempt is invalid"
            ) from exc
        if (
            type(self.identity) is not dict
            or self.identity != identity
            or type(self.cutoff_revision) is not int
            or not 1 <= self.cutoff_revision <= 256
            or validated != self.last_record
            or validated.revision != self.cutoff_revision
            or type(self.phase_history) is not tuple
            or len(self.phase_history) != self.cutoff_revision
            or any(type(phase) is not str for phase in self.phase_history)
            or self.phase_history[-1] != document["phase"]
            or type(self.witness_present_history) is not tuple
            or len(self.witness_present_history) != self.cutoff_revision
            or any(
                type(present) is not bool for present in self.witness_present_history
            )
            or self.witness_present_history[-1] != (witness is not None)
            or self.last_witness_state != witness_state
            or self.settlement_fingerprint != fingerprint
        ):
            raise ValueError(
                "Windows Worker native provisioning base attempt is invalid"
            )

    def to_dict(self) -> dict[str, object]:
        return {
            "attemptId": self.attempt_id,
            "cutoffRevision": self.cutoff_revision,
            "identity": self.identity,
            "lastRecord": self.last_record.to_dict(),
            "lastWitnessState": self.last_witness_state,
            "phaseHistory": list(self.phase_history),
            "settlementFingerprint": self.settlement_fingerprint,
            "witnessPresentHistory": list(self.witness_present_history),
        }

    @classmethod
    def from_dict(cls, value: object) -> Self:
        if (
            type(value) is not dict
            or set(value)
            != {
                "attemptId",
                "cutoffRevision",
                "identity",
                "lastRecord",
                "lastWitnessState",
                "phaseHistory",
                "settlementFingerprint",
                "witnessPresentHistory",
            }
            or type(value["lastRecord"]) is not dict
            or set(value["lastRecord"])
            != {"document", "documentDigest", "journalRevision", "recordVersion"}
            or type(value["lastRecord"]["recordVersion"]) is not int
            or value["lastRecord"]["recordVersion"] != 1
            or type(value["phaseHistory"]) is not list
            or type(value["witnessPresentHistory"]) is not list
        ):
            raise ValueError(
                "Windows Worker native provisioning base attempt is invalid"
            )
        record = value["lastRecord"]
        return cast(Callable[..., Self], cls)(
            attempt_id=value["attemptId"],
            identity=value["identity"],
            cutoff_revision=value["cutoffRevision"],
            last_record=_Record(
                revision=record["journalRevision"],
                document=record["document"],
                digest=record["documentDigest"],
            ),
            phase_history=tuple(value["phaseHistory"]),
            witness_present_history=tuple(value["witnessPresentHistory"]),
            last_witness_state=value["lastWitnessState"],
            settlement_fingerprint=value["settlementFingerprint"],
        )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _WindowsProvisioningBaseMethods(_WindowsPreparedSourceMethods):
    __slots__ = ()
    _preparation_label = "native provisioning"
    _wire_label = "Windows Worker native provisioning semantic base"
    _wire_lists = ("attemptIds", "retainedAttempts")
    _wire_errors = (KeyError, RecursionError, TypeError, UnicodeError, ValueError)
    _wire_capacity_label = "Windows Worker native provisioning base"
    scope_id: str
    store_id: str
    source_snapshot_digest: str
    retained_attempts: tuple[_WindowsProvisioningRetainedMethods, ...]
    attempt_ids: tuple[str, ...]
    record_digest: str
    version: int = 1
    _retained_type: ClassVar[type[_WindowsProvisioningRetainedMethods]]

    @classmethod
    def _bind_record_schema(cls) -> None:
        cls._bind_windows_wire_schema(
            _record_tuple_field(
                "retained_attempts", lambda value: cls._retained_type.from_dict(value)
            ),
            RecordField("attempt_ids", decoder=tuple, encoder=list),
        )

    def __post_init__(self) -> None:
        if (
            self._source_identity_invalid()
            or _DIGEST.fullmatch(self.source_snapshot_digest) is None
            or type(self.retained_attempts) is not tuple
            or any(
                type(item) is not self._retained_type for item in self.retained_attempts
            )
            or tuple(item.attempt_id for item in self.retained_attempts)
            != tuple(sorted({item.attempt_id for item in self.retained_attempts}))
            or type(self.attempt_ids) is not tuple
            or self.attempt_ids
            != tuple(item.attempt_id for item in self.retained_attempts)
            or type(self.version) is not int
            or self.version != 1
            or type(self.record_digest) is not str
            or self.record_digest
            != sha256(canonical_json_bytes(self._unsigned_dict())).hexdigest()
        ):
            raise ValueError(
                "Windows Worker native provisioning semantic base is invalid"
            )

    @classmethod
    def _from_source_read(cls, source: _SourceFacts, recovery: _RecoveryFacts) -> Self:
        attempts = recovery.native_provisioning_attempts
        if any(
            type(item) is not WindowsWorkerProvisioningAttemptV1 for item in attempts
        ):
            raise ValueError("Windows Worker native provisioning history is invalid")
        by_id = {item.attempt_id: item for item in attempts}
        if len(by_id) != len(attempts):
            raise ValueError("Windows Worker native provisioning history is invalid")
        files = {
            item.name: item for item in source.files if item.name.startswith(_PREFIX)
        }
        expected = {
            name
            for attempt_id in by_id
            for name in (_name(attempt_id), _name(attempt_id) + ".lock")
        }
        if set(files) != expected:
            raise ValueError("Windows Worker native provisioning source is absent")
        recovery_attempts = {item.attempt_id: item for item in recovery.attempts}
        if len(recovery_attempts) != len(recovery.attempts):
            raise ValueError(
                "Windows Worker native provisioning recovery join is invalid"
            )
        retained = []
        for attempt_id, attempt in sorted(by_id.items()):
            name = _name(attempt_id)
            raw = b"".join(
                _canonical(record.to_dict()) + b"\n" for record in attempt.records
            )
            source_file = files[name]
            lock_file = files[name + ".lock"]
            if (
                source_file.size != len(raw)
                or source_file.sha256_digest != sha256(raw).hexdigest()
                or lock_file.size != 1
                or lock_file.sha256_digest != sha256(b"\1").hexdigest()
            ):
                raise ValueError("Windows Worker native provisioning source changed")
            try:
                identity = _inventory_identity(name, raw)
                records, _ = WindowsWorkerProvisioningStateJournal(
                    Path.cwd() / name, identity=identity
                )._decode_raw(raw)
            except (ValueError, WindowsWorkerProvisioningStateJournalError) as exc:
                raise ValueError(
                    "Windows Worker native provisioning history is invalid"
                ) from exc
            observed = recovery_attempts.get(attempt_id)
            if (
                identity != attempt.identity
                or records != attempt.records
                or attempt.state_revision != len(records)
                or attempt.phase != records[-1].document["phase"]
                or attempt.phase_history
                != tuple(record.document["phase"] for record in records)
                or attempt.witness_present_history
                != tuple(record.document["witness"] is not None for record in records)
                or observed is None
                or observed.native_phase != attempt.phase
                or observed.native_revision != attempt.state_revision
                or observed.native_phase_history != attempt.phase_history
                or observed.native_witness_present_history
                != attempt.witness_present_history
                or observed.native_worker_request_fingerprint
                != identity["workerRequestFingerprint"]
                or observed.native_receipt_fingerprint != identity["receiptFingerprint"]
                or observed.native_job_name != identity["jobObjectName"]
            ):
                raise ValueError(
                    "Windows Worker native provisioning recovery join is invalid"
                )
            retained.append(
                cast(
                    Callable[..., _WindowsProvisioningRetainedMethods],
                    cls._retained_type,
                )(
                    attempt_id=attempt_id,
                    identity=identity,
                    cutoff_revision=len(records),
                    last_record=records[-1],
                    phase_history=attempt.phase_history,
                    witness_present_history=attempt.witness_present_history,
                    last_witness_state=attempt.last_witness_state,
                    settlement_fingerprint=attempt.settlement_fingerprint,
                )
            )
        ids = tuple(sorted(by_id))
        unsigned = {
            "attemptIds": list(ids),
            "retainedAttempts": [item.to_dict() for item in retained],
            "scopeId": source.scope_id,
            "sourceSnapshotDigest": source.snapshot_digest,
            "storeId": source.store_id,
            "version": 1,
        }
        return cast(Callable[..., Self], cls)(
            scope_id=source.scope_id,
            store_id=source.store_id,
            source_snapshot_digest=source.snapshot_digest,
            retained_attempts=tuple(retained),
            attempt_ids=ids,
            record_digest=sha256(canonical_json_bytes(unsigned)).hexdigest(),
        )
