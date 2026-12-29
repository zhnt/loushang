"""Backup-expiry histories and POSIX Journal over the existing storage owners."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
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
    JournalLoadPolicy,
    JournalRecordCodec,
)
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.plugin_management.private_data.journal import (
    _DEFAULT_MAX_RECORDS,
    _PrivateDataJournalStorage,
)
from loushang.harness.plugin_management.private_data.records import (
    PRIVATE_DATA_INSTALLATION_KEY_FIELD,
    PrivateDataRecordWire,
    _valid_digest,
    _valid_identity,
    private_data_identity_digest,
)
from loushang.harness.plugin_management.private_data.restore_journal import (
    PrivateDataRestoreConfirmation,
    PrivateDataRestoreEvent,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordField,
    RecordSchema,
    decode_nullable,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.plugin_management.private_data.deletion import (
        PrivateDataDeletionTarget,
    )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class ExpiryPlan(PrivateDataRecordWire):
    __slots__ = ()
    _label: ClassVar[str]
    _plugin_id: ClassVar[str]
    _backup_receipt_prefix: ClassVar[str]
    _restore_confirmation_prefix: ClassVar[str]
    _fingerprint_domain: ClassVar[bytes]

    installation_key: PluginInstallationKeyV1
    backup_id: str
    backup_receipt_id: str
    source_target_id: str
    confirmation_id: str
    restore_completion_digest: str
    restored_target_id: str
    desired_inventory_revision: int
    archive_root_identity: tuple[int, int, int, int, int]
    archive_target_id: str
    plan_version: int = 1

    def __post_init__(self) -> None:
        if (
            not isinstance(self.installation_key, PluginInstallationKeyV1)
            or self.installation_key.plugin_id != self._plugin_id
            or not _valid_digest(self.backup_id)
            or self.backup_receipt_id != self._backup_receipt_prefix + self.backup_id
            or not _has_prefix(self.source_target_id, "present:")
            or not _has_prefix(self.confirmation_id, self._restore_confirmation_prefix)
            or not _valid_digest(self.restore_completion_digest)
            or not _has_prefix(self.restored_target_id, "present:")
            or type(self.desired_inventory_revision) is not int
            or self.desired_inventory_revision < 0
            or not _valid_identity(self.archive_root_identity)
            or not _has_prefix(self.archive_target_id, "present:")
            or self.plan_version != 1
        ):
            raise ValueError(f"{self._label} backup expiry plan is invalid")

    @classmethod
    def require_installation(
        cls, plan: object, key: PluginInstallationKeyV1, *, label: str
    ) -> None:
        if not isinstance(plan, cls) or plan.installation_key != key:
            raise ValueError(f"{label} backup expiry plan is foreign")

    @property
    def fingerprint(self) -> str:
        return private_data_identity_digest(self._fingerprint_domain, self.to_dict())

    @classmethod
    def from_dict(cls, value: object) -> Self:
        document = cls._wire_document(value)
        if type(document["archiveRootIdentity"]) is not list:
            raise ValueError(f"{cls._label} backup expiry identity is invalid")
        return cls._wire_schema.decode(cls, document)


@dataclass(frozen=True, init=False, repr=False, eq=False)
class PrivateDataBackupExpiryConfirmationWire(PrivateDataRecordWire):
    __slots__ = ()
    _label: ClassVar[str]
    _confirmation_prefix: ClassVar[str]
    _confirmation_domain: ClassVar[bytes]

    plan_fingerprint: str
    actor_id: str
    policy_revision: str
    confirmation_id: str
    confirmation_version: int = 1

    def __post_init__(self) -> None:
        if (
            not _valid_digest(self.plan_fingerprint)
            or not _expiry_label(self.actor_id)
            or not _expiry_label(self.policy_revision)
            or self.confirmation_id
            != self._confirmation_id(
                self.plan_fingerprint, self.actor_id, self.policy_revision
            )
            or self.confirmation_version != 1
        ):
            raise ValueError(f"{self._label} backup expiry confirmation is invalid")

    @classmethod
    def _confirmation_id(cls, plan_fingerprint: str, actor_id: str, policy: str) -> str:
        return cls._confirmation_prefix + private_data_identity_digest(
            cls._confirmation_domain,
            {
                "actorId": actor_id,
                "planFingerprint": plan_fingerprint,
                "policyRevision": policy,
            },
        )

    @classmethod
    def create(cls, plan: ExpiryPlan, *, actor_id: str, policy_revision: str) -> Self:
        create: Callable[..., Self] = cls
        return create(
            plan_fingerprint=plan.fingerprint,
            actor_id=actor_id,
            policy_revision=policy_revision,
            confirmation_id=cls._confirmation_id(
                plan.fingerprint, actor_id, policy_revision
            ),
        )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class PrivateDataBackupExpiryReceiptWire(PrivateDataRecordWire):
    __slots__ = ()
    _label: ClassVar[str]
    _plugin_id: ClassVar[str]
    _confirmation_prefix: ClassVar[str]
    _receipt_prefix: ClassVar[str]
    _receipt_domain: ClassVar[bytes]

    installation_key: PluginInstallationKeyV1
    backup_id: str
    plan_fingerprint: str
    confirmation_id: str
    receipt_id: str
    receipt_version: int = 1

    def __post_init__(self) -> None:
        if (
            not isinstance(self.installation_key, PluginInstallationKeyV1)
            or self.installation_key.plugin_id != self._plugin_id
            or not _valid_digest(self.backup_id)
            or not _valid_digest(self.plan_fingerprint)
            or not _has_prefix(self.confirmation_id, self._confirmation_prefix)
            or self.receipt_id
            != self._receipt_id(self.plan_fingerprint, self.confirmation_id)
            or self.receipt_version != 1
        ):
            raise ValueError(f"{self._label} backup expiry receipt is invalid")

    @classmethod
    def _receipt_id(cls, plan_fingerprint: str, confirmation_id: str) -> str:
        return cls._receipt_prefix + expiry_confirmation_digest(
            cls._receipt_domain, confirmation_id, plan_fingerprint
        )

    @classmethod
    def create(
        cls, plan: ExpiryPlan, confirmation: PrivateDataBackupExpiryConfirmationWire
    ) -> Self:
        create: Callable[..., Self] = cls
        return create(
            installation_key=plan.installation_key,
            backup_id=plan.backup_id,
            plan_fingerprint=plan.fingerprint,
            confirmation_id=confirmation.confirmation_id,
            receipt_id=cls._receipt_id(plan.fingerprint, confirmation.confirmation_id),
        )


ExpiryPlan._bind_wire_schema(
    PRIVATE_DATA_INSTALLATION_KEY_FIELD,
    RecordField("archive_root_identity", decoder=tuple, encoder=list),
)
PrivateDataBackupExpiryConfirmationWire._bind_wire_schema()
PrivateDataBackupExpiryReceiptWire._bind_wire_schema(PRIVATE_DATA_INSTALLATION_KEY_FIELD)


def expiry_confirmation_digest(
    domain: bytes, confirmation_id: str, plan_fingerprint: str
) -> str:
    return private_data_identity_digest(
        domain, {"confirmationId": confirmation_id, "planFingerprint": plan_fingerprint}
    )


def _has_prefix(value: object, prefix: str) -> bool:
    return isinstance(value, str) and value.startswith(prefix)


def _expiry_label(value: object) -> bool:
    return (
        isinstance(value, str)
        and 0 < len(value) <= 128
        and value.strip() == value
        and all(character.isprintable() for character in value)
    )


class ExpiryHistoryEvent(Protocol):
    @property
    def revision(self) -> int: ...
    @property
    def phase(self) -> str: ...
    @property
    def plan(self) -> ExpiryPlan: ...
    @property
    def confirmation(self) -> object: ...
    @property
    def archive(self) -> object: ...
    @property
    def record_version(self) -> int: ...
    @property
    def receipt(self) -> object | None: ...


class _ExpiryWireRecord(Protocol):
    @classmethod
    def from_dict(cls, value: object) -> Self: ...

    def to_dict(self) -> dict[str, object]: ...


def _encode_optional(value: _ExpiryWireRecord | None) -> dict[str, object] | None:
    return None if value is None else value.to_dict()


class _ExpiryConfirmation(Protocol):
    @property
    def plan_fingerprint(self) -> str: ...


class _ArchiveReference(Protocol):
    @property
    def root_identity(self) -> tuple[int, int, int, int, int] | None: ...
    @property
    def target_id(self) -> str: ...


class _ExpiryArchiveWire(_ArchiveReference, _ExpiryWireRecord, Protocol):
    pass


_PlanT = TypeVar("_PlanT", bound=ExpiryPlan)
_RecordConfirmationT = TypeVar("_RecordConfirmationT", bound=_ExpiryConfirmation)


def plan_verified_backup_expiry(
    create: Callable[..., _PlanT],
    source: PrivateDataDeletionTarget,
    confirmation: PrivateDataRestoreConfirmation,
    completion: PrivateDataRestoreEvent,
    archive: _ArchiveReference,
    *,
    key: PluginInstallationKeyV1,
    backup_id: str,
    backup_receipt_id: str,
    restored_target_id: str,
    desired_inventory_revision: int,
) -> _PlanT:
    """Freeze the exact proof already captured under native Product custody."""
    return create(
        installation_key=key,
        backup_id=backup_id,
        backup_receipt_id=backup_receipt_id,
        source_target_id=source.target_id,
        confirmation_id=confirmation.confirmation_id,
        restore_completion_digest=completion.record_digest,
        restored_target_id=restored_target_id,
        desired_inventory_revision=desired_inventory_revision,
        archive_root_identity=archive.root_identity,
        archive_target_id=archive.target_id,
    )


def expiry_acceptance_matches(
    plan: object,
    confirmation: object,
    *,
    plan_type: type[_PlanT],
    confirmation_type: type[_RecordConfirmationT],
) -> bool:
    return (
        isinstance(plan, plan_type)
        and isinstance(confirmation, confirmation_type)
        and confirmation.plan_fingerprint == plan.fingerprint
    )


def matches_expiry_archive(archive: _ArchiveReference, plan: ExpiryPlan) -> bool:
    return (
        archive.root_identity == plan.archive_root_identity
        and archive.target_id == plan.archive_target_id
    )


def require_current_expiry_plan(
    plan: ExpiryPlan,
    preview: Callable[[PluginInstallationKeyV1, str, str], ExpiryPlan],
    *,
    label: str,
) -> None:
    if preview(plan.installation_key, plan.backup_id, plan.confirmation_id) != plan:
        raise ValueError(f"{label} backup expiry plan changed")


@dataclass(frozen=True, init=False, repr=False, eq=False)
class PrivateDataBackupExpiryEventWire(PrivateDataRecordWire):
    __slots__ = ()
    _label: ClassVar[str]
    _plan_type: ClassVar[type[ExpiryPlan]]
    _confirmation_type: ClassVar[type[PrivateDataBackupExpiryConfirmationWire]]
    _archive_type: ClassVar[type[_ExpiryArchiveWire]]
    _receipt_type: ClassVar[type[PrivateDataBackupExpiryReceiptWire]]
    _unstarted_effects_error: ClassVar[str]
    _unfinished_receipt_error: ClassVar[str]
    _require_receipt_type: ClassVar[bool] = False

    revision: int
    phase: Literal["confirmed", "started", "renamed", "completed"]
    plan: ExpiryPlan
    confirmation: PrivateDataBackupExpiryConfirmationWire
    archive: _ExpiryArchiveWire | None = None
    receipt: PrivateDataBackupExpiryReceiptWire | None = None
    record_version: int = 1

    def __post_init__(self) -> None:
        if (
            type(self.revision) is not int
            or self.revision < 1
            or self.phase not in {"confirmed", "started", "renamed", "completed"}
        ):
            raise ValueError(f"{self._label} backup expiry event is invalid")
        plan, confirmation = self.plan, self.confirmation
        if (
            not isinstance(plan, self._plan_type)
            or not isinstance(confirmation, self._confirmation_type)
            or confirmation.plan_fingerprint != plan.fingerprint
            or self.record_version != 1
        ):
            raise ValueError(f"{self._label} backup expiry event is invalid")
        archive, receipt = self.archive, self.receipt
        if self.phase == "confirmed":
            if archive is not None or receipt is not None:
                raise ValueError(self._unstarted_effects_error)
            return
        if not isinstance(archive, self._archive_type) or not matches_expiry_archive(
            archive, plan
        ):
            raise ValueError(f"{self._label} backup expiry archive changed")
        if self.phase == "completed":
            if (
                self._require_receipt_type
                and not isinstance(receipt, self._receipt_type)
            ) or receipt != self._receipt_type.create(plan, confirmation):
                raise ValueError(f"{self._label} backup expiry receipt changed")
        elif receipt is not None:
            raise ValueError(self._unfinished_receipt_error)

    @classmethod
    def _bind_expiry_event_schema(cls) -> RecordSchema:
        plan, confirmation = cls._plan_type, cls._confirmation_type
        return cls._bind_wire_schema(
            RecordField("plan", decoder=plan.from_dict, encoder=plan.to_dict),
            RecordField(
                "confirmation",
                decoder=confirmation.from_dict,
                encoder=confirmation.to_dict,
            ),
            RecordField(
                "archive",
                decoder=partial(decode_nullable, decoder=cls._archive_type.from_dict),
                encoder=_encode_optional,
            ),
            RecordField(
                "receipt",
                decoder=partial(decode_nullable, decoder=cls._receipt_type.from_dict),
                encoder=_encode_optional,
            ),
        )


def matches_expiry_restore_confirmation(
    plan: ExpiryPlan, confirmation: PrivateDataRestoreConfirmation,
) -> bool:
    return (
        confirmation.installation_key == plan.installation_key
        and confirmation.backup_id == plan.backup_id
        and confirmation.confirmation_id == plan.confirmation_id
        and confirmation.restore_completion_digest == plan.restore_completion_digest
        and confirmation.restored_target_id == plan.restored_target_id
    )


def require_expiry_restore_history(
    plan: ExpiryPlan,
    *,
    confirmations: Callable[[], tuple[PrivateDataRestoreConfirmation, ...]],
    restores: Callable[[], tuple[PrivateDataRestoreEvent, ...]],
    label: str,
) -> None:
    if not any(
        matches_expiry_restore_confirmation(plan, item) for item in confirmations()
    ):
        raise ValueError(f"{label} backup expiry confirmation changed")
    if not any(
        item.phase == "completed"
        and item.installation_key == plan.installation_key
        and item.backup_id == plan.backup_id
        and item.record_digest == plan.restore_completion_digest
        for item in restores()
    ):
        raise ValueError(f"{label} backup expiry restore history changed")


def validate_expiry_history(
    events: tuple[ExpiryHistoryEvent, ...], *, label: str
) -> None:
    previous: ExpiryHistoryEvent | None = None
    completed: set[str] = set()
    for revision, event in enumerate(events, start=1):
        if event.revision != revision:
            raise ValueError(f"{label} backup expiry revision changed")
        if event.phase == "confirmed":
            if previous is not None and previous.phase != "completed":
                raise ValueError(f"{label} backup expiry history overlaps")
            if event.plan.backup_id in completed:
                raise ValueError(f"{label} backup expiry was repeated")
        elif (
            previous is None
            or previous.plan != event.plan
            or previous.confirmation != event.confirmation
            or (event.phase == "started" and previous.phase != "confirmed")
            or (event.phase == "renamed" and previous.phase != "started")
            or (event.phase == "completed" and previous.phase != "renamed")
            or (
                event.phase in {"renamed", "completed"}
                and previous.archive != event.archive
            )
        ):
            raise ValueError(f"{label} backup expiry history changed")
        if event.phase == "completed":
            completed.add(event.plan.backup_id)
        previous = event


_AdvanceEventT = TypeVar("_AdvanceEventT", bound=ExpiryHistoryEvent)
_ConfirmationT = TypeVar("_ConfirmationT", bound=PrivateDataBackupExpiryConfirmationWire)
_ArchiveT = TypeVar("_ArchiveT")
_EventT = TypeVar("_EventT", bound=ExpiryHistoryEvent)


class ExpiryJournalTransitions(Generic[_AdvanceEventT]):
    """Exact confirmation and checkpoints over the native expiry journals."""

    __slots__ = ()
    _label: str
    _completed_phrase: ClassVar[str] = "was already completed"
    _event_wire_type: ClassVar[type[PrivateDataBackupExpiryEventWire] | None] = None

    @property
    def _event_factory(self) -> Callable[..., _AdvanceEventT]:
        raise NotImplementedError

    def _wire_event(self) -> type[PrivateDataBackupExpiryEventWire]:
        return self._event_wire_type or cast(type[PrivateDataBackupExpiryEventWire], self._event_factory)

    def _new_confirmation(
        self, plan: ExpiryPlan, *, actor_id: str, policy_revision: str
    ) -> PrivateDataBackupExpiryConfirmationWire:
        return self._wire_event()._confirmation_type.create(
            plan, actor_id=actor_id, policy_revision=policy_revision
        )

    def _scan(self) -> tuple[tuple[_AdvanceEventT, ...], int | None]:
        raise NotImplementedError

    def _append_current(
        self,
        before: tuple[_AdvanceEventT, ...],
        staged: int | None,
        event: _AdvanceEventT,
    ) -> _AdvanceEventT:
        raise NotImplementedError

    def _record_confirmation(self, plan: ExpiryPlan, confirmation: object) -> None:
        events, staged = self._scan()
        completed_error = f"{self._label} backup expiry {self._completed_phrase}"
        if events:
            last = events[-1]
            if last.phase != "completed":
                if staged is not None:
                    message = f"{self._label} backup expiry event needs recovery"
                    raise ValueError(message)
                if last.plan == plan and last.confirmation == confirmation:
                    return
                raise ValueError(f"Another {self._label} backup expiry is unfinished")
            if last.plan == plan:
                if staged is not None or last.confirmation != confirmation:
                    raise ValueError(completed_error)
                return
            if any(
                event.phase == "completed" and event.plan.backup_id == plan.backup_id
                for event in events
            ):
                raise ValueError(completed_error)
        event = self._event_factory(
            revision=len(events) + 1,
            phase="confirmed",
            plan=plan,
            confirmation=confirmation,
        )
        self._append_current(events, staged, event)

    def _begin_current(
        self, plan: ExpiryPlan, confirmation: object, archive: object
    ) -> _AdvanceEventT:
        events, staged = self._scan()
        if not events or (
            events[-1].plan != plan or events[-1].confirmation != confirmation
        ):
            raise ValueError(f"{self._label} backup expiry confirmation changed")
        prior = events[-1]
        if prior.phase != "confirmed":
            if staged is not None or prior.archive != archive:
                raise ValueError(f"{self._label} backup expiry archive changed")
            return prior
        event = self._event_factory(
            revision=len(events) + 1,
            phase="started",
            plan=plan,
            confirmation=confirmation,
            archive=archive,
        )
        return self._append_current(events, staged, event)

    def _advance_current(
        self, prior: _AdvanceEventT, phase: Literal["renamed", "completed"]
    ) -> _AdvanceEventT:
        events, staged = self._scan()
        if not events or events[-1] != prior:
            raise ValueError(f"{self._label} backup expiry checkpoint changed")
        if prior.phase == phase:
            if staged is not None:
                raise ValueError(f"{self._label} backup expiry event needs recovery")
            return prior
        if (phase == "renamed" and prior.phase != "started") or (
            phase == "completed" and prior.phase != "renamed"
        ):
            raise ValueError(f"{self._label} backup expiry checkpoint is out of order")
        event = self._event_factory(
            revision=len(events) + 1,
            phase=phase,
            plan=prior.plan,
            confirmation=prior.confirmation,
            archive=prior.archive,
            receipt=(
                self._wire_event()._receipt_type.create(
                    prior.plan, cast(PrivateDataBackupExpiryConfirmationWire, prior.confirmation)
                )
                if phase == "completed"
                else None
            ),
        )
        return self._append_current(events, staged, event)


PRIVATE_DATA_BACKUP_EXPIRY_JOURNAL_NAME = "private-data-backup-expiries.jsonl"


class PrivateDataExpiryJournal(
    ExpiryJournalTransitions[_EventT],
    _PrivateDataJournalStorage[_EventT],
    Generic[_PlanT, _ConfirmationT, _ArchiveT, _EventT],
):
    """One append-only exact attempt at a time in the Product state root."""

    _journal_label = "backup expiry"
    _duplicate_message = "{label} backup expiry repeats a field"
    _unsafe_journal = "{label} backup expiry journal is unsafe"
    _unsafe_parent = "{label} backup expiry state root is not private"

    def __init__(self, path: Path, *, codec: JournalRecordCodec[_EventT]) -> None:
        super().__init__(path, codec=codec)
        self._write_policy = JournalLoadPolicy(partial_tail="repair")

    def events(self) -> tuple[_EventT, ...]:
        with self._read_lock():
            return self._load(self._read_policy)

    @staticmethod
    def confirm_current(
        plan: _PlanT, *,
        plan_type: type[_PlanT],
        preview: Callable[[PluginInstallationKeyV1, str, str], _PlanT],
        open_journal: Callable[[], PrivateDataExpiryJournal[_PlanT, _ConfirmationT, _ArchiveT, _EventT]],
        actor_id: str, policy_revision: str,
    ) -> _ConfirmationT:
        if not isinstance(plan, plan_type):
            raise TypeError(f"{plan_type._label} backup expiry plan is required")
        require_current_expiry_plan(plan, preview, label=plan_type._label)
        return open_journal().confirm(plan, actor_id=actor_id, policy_revision=policy_revision)

    def confirm(
        self,
        plan: _PlanT,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> _ConfirmationT:
        confirmation = cast(
            _ConfirmationT,
            self._new_confirmation(plan, actor_id=actor_id, policy_revision=policy_revision),
        )
        with self._write_lock():
            self._record_confirmation(plan, confirmation)
        return confirmation

    def begin(
        self,
        plan: _PlanT,
        confirmation: _ConfirmationT,
        archive: _ArchiveT,
    ) -> _EventT:
        with self._write_lock():
            return self._begin_current(plan, confirmation, archive)

    def advance(
        self, prior: _EventT, phase: Literal["renamed", "completed"]
    ) -> _EventT:
        if phase not in {"renamed", "completed"}:
            raise ValueError(f"{self._label} backup expiry transition is invalid")
        with self._write_lock():
            return self._advance_current(prior, phase)

    def _append(self, event: _EventT) -> None:
        if event.revision > self._max_records:
            raise ValueError(f"{self._label} backup expiry journal is full")
        self._journal.append(event)

    def _load(self, policy: JournalLoadPolicy) -> tuple[_EventT, ...]:
        events = self._load_bounded(
            policy, max_bytes=self._max_bytes, max_records=lambda: self._max_records
        )
        validate_expiry_history(events, label=self._label)
        return events

    @property
    def _max_records(self) -> int:
        return _DEFAULT_MAX_RECORDS

    @property
    def _max_bytes(self) -> int:
        return 64 * 1024 * 1024

    def _scan(self) -> tuple[tuple[_EventT, ...], int | None]:
        return self._load(self._write_policy), None

    def _append_current(
        self, before: tuple[_EventT, ...], staged: int | None, event: _EventT
    ) -> _EventT:
        self._append(event)
        return event


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management._private_data_expiry"
)
