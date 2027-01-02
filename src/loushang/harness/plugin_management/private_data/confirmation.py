"""Durable evidence that one exact private-data plan was separately confirmed.

Only a trusted Product/operator command may record a confirmation. This owner
does not delete data or authorize Package remove/GC to do so.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from loushang.harness.journal import (
    FunctionalJournalRecordCodec,
    JournalCodecError,
    JournalLoadPolicy,
)
from loushang.harness.journal.codec import decode_json_record
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.plugin_management.private_data.deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.plugin_management.private_data.journal import (
    _PrivateDataJournalStorage,
)
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.sdk_surface import _restore_module_identities

PRIVATE_DATA_CONFIRMATION_RECORD_VERSION = 1
PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME = "private-data-confirmations.jsonl"


@dataclass(frozen=True, slots=True)
class PluginPrivateDataConfirmationRecordV1:
    record_revision: int
    plan: PluginPrivateDataDeletionPlanV1
    confirmation: PluginPrivateDataDeletionConfirmationV1
    actor_id: str
    policy_revision: str
    record_version: int = PRIVATE_DATA_CONFIRMATION_RECORD_VERSION

    def __post_init__(self) -> None:
        if type(self.record_revision) is not int or self.record_revision < 1:
            raise ValueError("Private-data confirmation revision is invalid")
        if not isinstance(self.plan, PluginPrivateDataDeletionPlanV1) or not isinstance(
            self.confirmation, PluginPrivateDataDeletionConfirmationV1
        ):
            raise TypeError("Private-data confirmation requires an exact plan")
        if self.confirmation.plan_fingerprint != self.plan.fingerprint:
            raise ValueError("Private-data confirmation plan changed")
        if not isinstance(self.actor_id, str) or not self.actor_id.strip():
            raise ValueError("Private-data confirmation actor is required")
        if (
            not isinstance(self.policy_revision, str)
            or not self.policy_revision.strip()
        ):
            raise ValueError("Private-data confirmation policy is required")
        if (
            type(self.record_version) is not int
            or self.record_version != PRIVATE_DATA_CONFIRMATION_RECORD_VERSION
        ):
            raise ValueError("Unsupported private-data confirmation record")

    def to_dict(self) -> dict[str, object]:
        return {
            "actorId": self.actor_id,
            "confirmation": self.confirmation.to_dict(),
            "plan": self.plan.to_dict(),
            "policyRevision": self.policy_revision,
            "recordRevision": self.record_revision,
            "recordVersion": self.record_version,
        }

    @classmethod
    def from_dict(cls, value: object) -> PluginPrivateDataConfirmationRecordV1:
        if type(value) is not dict or set(value) != {
            "actorId",
            "confirmation",
            "plan",
            "policyRevision",
            "recordRevision",
            "recordVersion",
        }:
            raise JournalCodecError(
                "Private-data confirmation fields are invalid",
                code="invalid_private_data_confirmation_record",
            )
        try:
            return cls(
                record_revision=value["recordRevision"],
                plan=PluginPrivateDataDeletionPlanV1.from_dict(value["plan"]),
                confirmation=PluginPrivateDataDeletionConfirmationV1.from_dict(
                    value["confirmation"]
                ),
                actor_id=value["actorId"],
                policy_revision=value["policyRevision"],
                record_version=value["recordVersion"],
            )
        except (TypeError, ValueError) as exc:
            raise JournalCodecError(
                "Private-data confirmation record is invalid",
                code="invalid_private_data_confirmation_record",
            ) from exc


_CODEC = FunctionalJournalRecordCodec(
    encoder=PluginPrivateDataConfirmationRecordV1.to_dict,
    decoder=PluginPrivateDataConfirmationRecordV1.from_dict,
)


class PluginPrivateDataConfirmationJournal(
    _PrivateDataJournalStorage[PluginPrivateDataConfirmationRecordV1]
):
    """Replayable confirmation authority, injected into the deletion boundary."""

    _label = "Private-data confirmation"
    _duplicate_message = "{label} has a duplicate JSON key"
    _unsafe_journal = "{label} journal is unsafe"
    _unsafe_parent = "{label} parent is not private"
    _posix_only = True

    def __init__(self, path: str | Path) -> None:
        candidate = Path(path)
        if not candidate.is_absolute() or ".." in candidate.parts:
            raise ValueError("Private-data confirmation journal path must be absolute")
        super().__init__(candidate, codec=_CODEC)
        self._write_load_policy = JournalLoadPolicy(partial_tail="repair")

    def record_confirmation(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> PluginPrivateDataConfirmationRecordV1:
        if not isinstance(plan, PluginPrivateDataDeletionPlanV1) or not isinstance(
            confirmation, PluginPrivateDataDeletionConfirmationV1
        ):
            raise TypeError("Exact private-data plan and confirmation are required")
        if confirmation.plan_fingerprint != plan.fingerprint:
            raise ValueError("Private-data confirmation plan changed")
        with self._write_lock():
            records = self._load_unlocked()
            prior = next(
                (
                    record
                    for record in records
                    if record.confirmation.confirmation_id
                    == confirmation.confirmation_id
                ),
                None,
            )
            proposed = PluginPrivateDataConfirmationRecordV1(
                record_revision=(
                    prior.record_revision if prior is not None else len(records) + 1
                ),
                plan=plan,
                confirmation=confirmation,
                actor_id=actor_id,
                policy_revision=policy_revision,
            )
            if prior is not None:
                if prior != proposed:
                    raise ValueError("Private-data confirmation identity was reused")
                return prior
            self._journal.append(proposed)
            return proposed

    def is_confirmed(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> bool:
        if not isinstance(plan, PluginPrivateDataDeletionPlanV1) or not isinstance(
            confirmation, PluginPrivateDataDeletionConfirmationV1
        ):
            raise TypeError("Exact private-data plan and confirmation are required")
        with self._read_lock(check_existing=True):
            records = self._load_unlocked(load_policy=self._read_policy)
        return any(
            record.plan == plan and record.confirmation == confirmation
            for record in records
        )

    def _load_unlocked(
        self, *, load_policy: JournalLoadPolicy | None = None
    ) -> tuple[PluginPrivateDataConfirmationRecordV1, ...]:
        records = self._load_existing(load_policy or self._write_load_policy)
        if records is None:
            return ()
        seen_ids: set[str] = set()
        for revision, record in enumerate(records, start=1):
            confirmation_id = record.confirmation.confirmation_id
            if record.record_revision != revision or confirmation_id in seen_ids:
                raise ValueError("Private-data confirmation journal is inconsistent")
            seen_ids.add(confirmation_id)
        return records

__all__ = [
    "PRIVATE_DATA_CONFIRMATION_RECORD_VERSION",
    "PluginPrivateDataConfirmationJournal",
    "PluginPrivateDataConfirmationRecordV1",
]


class WindowsPrivateDataConfirmationCustody:
    """Persist and read one immutable confirmation inside Product custody."""

    __slots__ = ()
    _confirmation_label: ClassVar[str]
    _confirmation_owner_id: ClassVar[str]
    _confirmation_max_bytes: ClassVar[int] = 16 * 1024
    _write_max_bytes: ClassVar[int]
    _confirmation_io: ClassVar[WindowsPrivateReceiptIO]

    def _require_key(self, key: PluginInstallationKeyV1) -> None:
        raise NotImplementedError

    def _require_plan(
        self, plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> None:
        if (
            not isinstance(plan, PluginPrivateDataDeletionPlanV1)
            or not isinstance(confirmation, PluginPrivateDataDeletionConfirmationV1)
            or plan.owner_id != self._confirmation_owner_id
            or len(plan.target_id) > 80
            or len(confirmation.confirmation_id.encode("utf-8")) > 256
            or confirmation.plan_fingerprint != plan.fingerprint
        ):
            raise ValueError(f"{self._confirmation_label} confirmation plan is invalid")
        self._require_key(plan.installation_key)

    def _hold_current_target(self, plan: PluginPrivateDataDeletionPlanV1) -> AbstractContextManager[None]:
        raise NotImplementedError

    def _confirmation_descriptor(self, *, read_only: bool) -> AbstractContextManager[object]:
        raise NotImplementedError

    def _record_path(self, confirmation: PluginPrivateDataDeletionConfirmationV1) -> Path:
        raise NotImplementedError

    def record_confirmation(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> PluginPrivateDataConfirmationRecordV1:
        """Accept one unchanged preview and finish any exact staged retry."""
        self._require_plan(plan, confirmation)
        with self._hold_current_target(plan):
            record = PluginPrivateDataConfirmationRecordV1(
                record_revision=1,
                plan=plan,
                confirmation=confirmation,
                actor_id=actor_id,
                policy_revision=policy_revision,
            )
            payload = canonical_json_bytes(record.to_dict()) + b"\n"
            label = self._confirmation_label
            maximum_bytes = self._confirmation_max_bytes
            if len(payload) > maximum_bytes:
                raise ValueError(f"{label} confirmation is too large")
            path = self._record_path(confirmation)
            io = self._confirmation_io
            with self._confirmation_descriptor(read_only=False):
                existing = io.read_private_receipt(
                    path, maximum_bytes=maximum_bytes, allow_unpublished_stage=True
                )
                if existing is not None:
                    if self._decode(existing) != record:
                        raise ValueError(f"{label} confirmation ID was reused")
                    return record
                io.write_private_receipt(path, payload, maximum_bytes=self._write_max_bytes)
                if io.read_private_receipt(path, maximum_bytes=maximum_bytes) != payload:
                    raise ValueError(f"{label} confirmation changed")
            return record

    def is_confirmed(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> bool:
        """Read and compare one exact receipt without writing or finishing a stage."""
        self._require_plan(plan, confirmation)
        with self._confirmation_descriptor(read_only=True):
            raw = self._confirmation_io.read_private_receipt(
                self._record_path(confirmation), maximum_bytes=self._confirmation_max_bytes
            )
            record = None if raw is None else self._decode(raw)
            return record is not None and record.plan == plan and record.confirmation == confirmation

    @classmethod
    def _decode(cls, raw: bytes) -> PluginPrivateDataConfirmationRecordV1:
        label = f"{cls._confirmation_label} confirmation"
        record = decode_json_record(raw, PluginPrivateDataConfirmationRecordV1.from_dict, label=label)
        if record.record_revision != 1 or raw != canonical_json_bytes(record.to_dict()) + b"\n":
            raise ValueError(f"{label} is noncanonical")
        return record


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.private_data_confirmation"
)
