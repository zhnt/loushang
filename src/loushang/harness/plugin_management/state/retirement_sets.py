from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager, suppress
from contextvars import ContextVar
from dataclasses import dataclass, replace
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import Literal, Protocol

from loushang.foundation.json import (
    _unique_json_object_hook,
)
from loushang.harness.journal import (
    DURABLE_LOCKED_JOURNAL,
    SORTED_UNICODE_JSONL_FORMAT,
    FunctionalJournalRecordCodec,
    JournalCodecError,
    JournalFileError,
    JournalLoadPolicy,
    JsonlSnapshot,
    append_jsonl_record,
    append_jsonl_records,
    decode_jsonl,
    encode_jsonl_record,
    journal_file_lock,
    journal_file_read_lock,
    load_jsonl,
)
from loushang.harness.journal._lookup import (
    _identity,
    decode_index_record,
    journal_index,
    observe_append,
)
from loushang.harness.plugin_management.model.records import (
    _record_document,
    _require_nonempty,
    _require_positive_integer,
)
from loushang.harness.plugin_management.model.records import (
    _require_digest as _require_sha256,
)
from loushang.harness.plugin_management.state.retirement import (
    PluginRetirementIntentSnapshotV1,
    PluginRetirementIntentV1,
    PluginRetirementRecordCodecError,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordField,
    RecordSchema,
)
from loushang.harness.resources.plugins._strict_json import StrictPluginJsonCodec
from loushang.harness.sdk_surface import _restore_module_identities

PLUGIN_OWNER_RETIREMENT_TARGET_VERSION = 1
PLUGIN_OWNER_RETIREMENT_PLAN_VERSION = 1
PLUGIN_OWNER_RETIREMENT_OUTCOME_VERSION = 1
PLUGIN_RETIREMENT_SET_EVENT_VERSION = 1

PluginOwnerRetirementDisposition = Literal[
    "succeeded",
    "retryable_failure",
    "terminal_failure",
]
PluginRetirementSetEventKind = Literal[
    "opened",
    "plan_committed",
    "outcome_recorded",
]
PluginRetirementSetState = Literal[
    "collecting",
    "retiring",
    "succeeded",
    "retryable_failure",
    "terminal_failure",
]

_OUTCOME_DISPOSITIONS = frozenset(
    {"succeeded", "retryable_failure", "terminal_failure"}
)
_RESULT_CODE_CHARACTERS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789._-:")


class PluginRetirementSetRecordCodecError(JournalCodecError):
    """Strict owner-retirement aggregate record decoding failure."""


class PluginRetirementSetError(RuntimeError):
    """Fail-closed owner-retirement aggregate error with a stable code."""

    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


class PluginRetirementIntentSourcePort(Protocol):
    @property
    def path(self) -> Path: ...

    def snapshot(self) -> PluginRetirementIntentSnapshotV1: ...


@dataclass(frozen=True, slots=True)
class PluginOwnerRetirementTargetV1:
    target_id: str
    owner_reference: str
    owner_generation_reference: str
    retirement_handle: str
    contribution_ids: tuple[str, ...]
    target_version: int = PLUGIN_OWNER_RETIREMENT_TARGET_VERSION

    def __post_init__(self) -> None:
        _require_sha256(self.target_id, name="owner retirement target id")
        for value, name in (
            (self.owner_reference, "owner reference"),
            (self.owner_generation_reference, "owner generation reference"),
            (self.retirement_handle, "owner retirement handle"),
        ):
            _require_nonempty(value, name=name)
        _require_sorted_unique_nonempty_strings(
            self.contribution_ids,
            name="owner retirement contribution ids",
            allow_empty=False,
        )
        _require_version(
            self.target_version,
            expected=PLUGIN_OWNER_RETIREMENT_TARGET_VERSION,
        )
        if self.target_id != owner_retirement_target_id(
            owner_reference=self.owner_reference,
            owner_generation_reference=self.owner_generation_reference,
            retirement_handle=self.retirement_handle,
            contribution_ids=self.contribution_ids,
        ):
            raise ValueError("Owner retirement target id does not match its fields")

    @classmethod
    def create(
        cls,
        *,
        owner_reference: str,
        owner_generation_reference: str,
        retirement_handle: str,
        contribution_ids: tuple[str, ...],
    ) -> PluginOwnerRetirementTargetV1:
        return cls(
            target_id=owner_retirement_target_id(
                owner_reference=owner_reference,
                owner_generation_reference=owner_generation_reference,
                retirement_handle=retirement_handle,
                contribution_ids=contribution_ids,
            ),
            owner_reference=owner_reference,
            owner_generation_reference=owner_generation_reference,
            retirement_handle=retirement_handle,
            contribution_ids=contribution_ids,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "contributionIds": list(self.contribution_ids),
            "ownerGenerationReference": self.owner_generation_reference,
            "ownerReference": self.owner_reference,
            "retirementHandle": self.retirement_handle,
            "targetId": self.target_id,
            "targetVersion": self.target_version,
        }

    @classmethod
    def from_dict(cls, value: object) -> PluginOwnerRetirementTargetV1:
        document = _decode_document(
            value,
            name="Plugin owner retirement target",
            schema=_PLUGINOWNERRETIREMENTTARGET_SCHEMA,
            version=PLUGIN_OWNER_RETIREMENT_TARGET_VERSION,
            version_field="targetVersion",
        )
        try:
            return _PLUGINOWNERRETIREMENTTARGET_SCHEMA.decode(cls, document)
        except PluginRetirementSetRecordCodecError:
            raise
        except (TypeError, ValueError) as exc:
            raise _invalid_record(str(exc)) from exc


@dataclass(frozen=True, slots=True)
class PluginOwnerRetirementPlanV1:
    plan_id: str
    retirement_id: str
    owner_closure_reference: str
    targets: tuple[PluginOwnerRetirementTargetV1, ...]
    plan_version: int = PLUGIN_OWNER_RETIREMENT_PLAN_VERSION

    def __post_init__(self) -> None:
        _require_sha256(self.plan_id, name="owner retirement plan id")
        _require_sha256(self.retirement_id, name="retirement id")
        _require_nonempty(
            self.owner_closure_reference,
            name="owner closure reference",
        )
        if self.targets != tuple(sorted(self.targets, key=lambda item: item.target_id)):
            raise ValueError("Owner retirement targets must be sorted by target id")
        target_ids = tuple(target.target_id for target in self.targets)
        owner_generations = tuple(
            (target.owner_reference, target.owner_generation_reference)
            for target in self.targets
        )
        handles = tuple(target.retirement_handle for target in self.targets)
        for values, name in (
            (target_ids, "owner retirement target ids"),
            (owner_generations, "owner generation pairs"),
            (handles, "owner retirement handles"),
        ):
            if len(values) != len(set(values)):
                raise ValueError(f"{name} must be unique")
        _require_version(
            self.plan_version,
            expected=PLUGIN_OWNER_RETIREMENT_PLAN_VERSION,
        )
        if self.plan_id != owner_retirement_plan_id(
            retirement_id=self.retirement_id,
            owner_closure_reference=self.owner_closure_reference,
            targets=self.targets,
        ):
            raise ValueError("Owner retirement plan id does not match its fields")

    @classmethod
    def create(
        cls,
        *,
        retirement_id: str,
        owner_closure_reference: str,
        targets: tuple[PluginOwnerRetirementTargetV1, ...],
    ) -> PluginOwnerRetirementPlanV1:
        return cls(
            plan_id=owner_retirement_plan_id(
                retirement_id=retirement_id,
                owner_closure_reference=owner_closure_reference,
                targets=targets,
            ),
            retirement_id=retirement_id,
            owner_closure_reference=owner_closure_reference,
            targets=targets,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "ownerClosureReference": self.owner_closure_reference,
            "planId": self.plan_id,
            "planVersion": self.plan_version,
            "retirementId": self.retirement_id,
            "targets": [target.to_dict() for target in self.targets],
        }

    @classmethod
    def from_dict(cls, value: object) -> PluginOwnerRetirementPlanV1:
        document = _decode_document(
            value,
            name="Plugin owner retirement plan",
            schema=_PLUGINOWNERRETIREMENTPLAN_SCHEMA,
            version=PLUGIN_OWNER_RETIREMENT_PLAN_VERSION,
            version_field="planVersion",
        )
        try:
            targets_value = document["targets"]
            if not isinstance(targets_value, list):
                raise ValueError("Owner retirement targets must be a JSON array")
            document["targets"] = targets_value
            return _PLUGINOWNERRETIREMENTPLAN_SCHEMA.decode(cls, document)
        except PluginRetirementSetRecordCodecError:
            raise
        except (TypeError, ValueError) as exc:
            raise _invalid_record(str(exc)) from exc


@dataclass(frozen=True, slots=True)
class PluginOwnerRetirementOutcomeV1:
    retirement_id: str
    target_id: str
    operation_id: str
    idempotency_key: str
    attempt: int
    disposition: PluginOwnerRetirementDisposition
    result_code: str
    owner_outcome_reference: str
    outcome_version: int = PLUGIN_OWNER_RETIREMENT_OUTCOME_VERSION

    def __post_init__(self) -> None:
        _require_sha256(self.retirement_id, name="retirement id")
        _require_sha256(self.target_id, name="owner retirement target id")
        for value, name in (
            (self.operation_id, "owner retirement operation id"),
            (self.idempotency_key, "owner retirement idempotency key"),
            (self.owner_outcome_reference, "owner outcome reference"),
        ):
            _require_nonempty(value, name=name)
        _require_positive_integer(self.attempt, name="owner retirement attempt")
        if self.disposition not in _OUTCOME_DISPOSITIONS:
            raise ValueError("Unsupported owner retirement outcome disposition")
        _require_result_code(self.result_code)
        _require_version(
            self.outcome_version,
            expected=PLUGIN_OWNER_RETIREMENT_OUTCOME_VERSION,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "attempt": self.attempt,
            "disposition": self.disposition,
            "idempotencyKey": self.idempotency_key,
            "operationId": self.operation_id,
            "outcomeVersion": self.outcome_version,
            "ownerOutcomeReference": self.owner_outcome_reference,
            "resultCode": self.result_code,
            "retirementId": self.retirement_id,
            "targetId": self.target_id,
        }

    @classmethod
    def from_dict(cls, value: object) -> PluginOwnerRetirementOutcomeV1:
        document = _decode_document(
            value,
            name="Plugin owner retirement outcome",
            schema=_PLUGINOWNERRETIREMENTOUTCOME_SCHEMA,
            version=PLUGIN_OWNER_RETIREMENT_OUTCOME_VERSION,
            version_field="outcomeVersion",
        )
        try:
            disposition = _wire_string(
                document["disposition"],
                name="owner retirement outcome disposition",
            )
            if disposition not in _OUTCOME_DISPOSITIONS:
                raise ValueError("Unsupported owner retirement outcome disposition")
            document["disposition"] = disposition
            return _PLUGINOWNERRETIREMENTOUTCOME_SCHEMA.decode(cls, document)
        except PluginRetirementSetRecordCodecError:
            raise
        except (TypeError, ValueError) as exc:
            raise _invalid_record(str(exc)) from exc


@dataclass(frozen=True, slots=True)
class PluginRetirementSetEventV1:
    journal_revision: int
    event_kind: PluginRetirementSetEventKind
    intent: PluginRetirementIntentV1 | None
    plan: PluginOwnerRetirementPlanV1 | None
    outcome: PluginOwnerRetirementOutcomeV1 | None
    record_version: int = PLUGIN_RETIREMENT_SET_EVENT_VERSION

    def __post_init__(self) -> None:
        _require_positive_integer(self.journal_revision, name="journal revision")
        if self.event_kind not in {"opened", "plan_committed", "outcome_recorded"}:
            raise ValueError("Unsupported Plugin retirement set event kind")
        _require_version(
            self.record_version,
            expected=PLUGIN_RETIREMENT_SET_EVENT_VERSION,
        )
        expected = {
            "opened": (True, False, False),
            "plan_committed": (False, True, False),
            "outcome_recorded": (False, False, True),
        }[self.event_kind]
        actual = (
            self.intent is not None,
            self.plan is not None,
            self.outcome is not None,
        )
        if actual != expected:
            raise ValueError("Plugin retirement set payload does not match event kind")

    @property
    def retirement_id(self) -> str:
        if self.intent is not None:
            return self.intent.retirement_id
        if self.plan is not None:
            return self.plan.retirement_id
        if self.outcome is None:
            raise AssertionError("Retirement set event payload is missing")
        return self.outcome.retirement_id

    @classmethod
    def opened(
        cls, *, journal_revision: int, intent: PluginRetirementIntentV1
    ) -> PluginRetirementSetEventV1:
        return cls(
            journal_revision=journal_revision,
            event_kind="opened",
            intent=intent,
            plan=None,
            outcome=None,
        )

    @classmethod
    def plan_committed(
        cls, *, journal_revision: int, plan: PluginOwnerRetirementPlanV1
    ) -> PluginRetirementSetEventV1:
        return cls(
            journal_revision=journal_revision,
            event_kind="plan_committed",
            intent=None,
            plan=plan,
            outcome=None,
        )

    @classmethod
    def outcome_recorded(
        cls, *, journal_revision: int, outcome: PluginOwnerRetirementOutcomeV1
    ) -> PluginRetirementSetEventV1:
        return cls(
            journal_revision=journal_revision,
            event_kind="outcome_recorded",
            intent=None,
            plan=None,
            outcome=outcome,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "eventKind": self.event_kind,
            "intent": None if self.intent is None else self.intent.to_dict(),
            "journalRevision": self.journal_revision,
            "outcome": None if self.outcome is None else self.outcome.to_dict(),
            "plan": None if self.plan is None else self.plan.to_dict(),
            "recordVersion": self.record_version,
        }

    @classmethod
    def from_dict(cls, value: object) -> PluginRetirementSetEventV1:
        document = _decode_document(
            value,
            name="Plugin retirement set event",
            schema=_PLUGINRETIREMENTSETEVENT_SCHEMA,
            version=PLUGIN_RETIREMENT_SET_EVENT_VERSION,
            version_field="recordVersion",
        )
        try:
            event_kind = _wire_string(
                document["eventKind"], name="retirement set event kind"
            )
            if event_kind not in {"opened", "plan_committed", "outcome_recorded"}:
                raise ValueError("Unsupported Plugin retirement set event kind")
            document["eventKind"] = event_kind
            return _PLUGINRETIREMENTSETEVENT_SCHEMA.decode(cls, document)
        except PluginRetirementSetRecordCodecError:
            raise
        except (PluginRetirementRecordCodecError, TypeError, ValueError) as exc:
            raise _invalid_record(str(exc)) from exc


PLUGIN_RETIREMENT_SET_EVENT_CODEC = FunctionalJournalRecordCodec(
    encoder=PluginRetirementSetEventV1.to_dict,
    decoder=PluginRetirementSetEventV1.from_dict,
)


@dataclass(frozen=True, slots=True)
class PluginRetirementSetSnapshotV1:
    intent: PluginRetirementIntentV1
    plan: PluginOwnerRetirementPlanV1 | None
    latest_outcomes: tuple[PluginOwnerRetirementOutcomeV1, ...]
    state: PluginRetirementSetState

    def __post_init__(self) -> None:
        if (
            self.plan is not None
            and self.plan.retirement_id != self.intent.retirement_id
        ):
            raise ValueError("Retirement set plan does not match intent")
        if self.plan is None and self.latest_outcomes:
            raise ValueError("Retirement set outcomes require a sealed plan")
        if self.latest_outcomes != tuple(
            sorted(self.latest_outcomes, key=lambda outcome: outcome.target_id)
        ):
            raise ValueError("Retirement set outcomes must be sorted by target id")
        if len({outcome.target_id for outcome in self.latest_outcomes}) != len(
            self.latest_outcomes
        ):
            raise ValueError("Retirement set outcomes must be unique by target")
        target_ids = (
            frozenset()
            if self.plan is None
            else frozenset(target.target_id for target in self.plan.targets)
        )
        if any(
            outcome.retirement_id != self.intent.retirement_id
            or outcome.target_id not in target_ids
            for outcome in self.latest_outcomes
        ):
            raise ValueError("Retirement set outcome does not match its plan")
        if self.state != _derive_state(self.plan, self.latest_outcomes):
            raise ValueError("Retirement set state does not match evidence")


@dataclass(frozen=True, slots=True)
class PluginRetirementSetInventorySnapshotV1:
    journal_revision: int
    sets: tuple[PluginRetirementSetSnapshotV1, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.journal_revision, int)
            or isinstance(self.journal_revision, bool)
            or self.journal_revision < 0
        ):
            raise ValueError("Retirement set journal revision must be non-negative")
        if self.sets != tuple(
            sorted(self.sets, key=lambda item: item.intent.retirement_id)
        ):
            raise ValueError("Retirement sets must be sorted by retirement id")
        if len({item.intent.retirement_id for item in self.sets}) != len(self.sets):
            raise ValueError("Retirement sets must be unique")

    def retirement_set(
        self, retirement_id: str
    ) -> PluginRetirementSetSnapshotV1 | None:
        for item in self.sets:
            if item.intent.retirement_id == retirement_id:
                return item
        return None


@dataclass(slots=True)
class _MutableRetirementSet:
    intent: PluginRetirementIntentV1
    plan: PluginOwnerRetirementPlanV1 | None
    outcomes: list[PluginOwnerRetirementOutcomeV1]
    latest_by_target: dict[str, PluginOwnerRetirementOutcomeV1]


@dataclass(slots=True)
class _ReplayedRetirementSets:
    events: tuple[PluginRetirementSetEventV1, ...]
    sets: dict[str, _MutableRetirementSet]
    outcome_by_operation: dict[tuple[str, str, str], PluginOwnerRetirementOutcomeV1]
    outcome_by_idempotency: dict[tuple[str, str, str], PluginOwnerRetirementOutcomeV1]


@dataclass(frozen=True, slots=True)
class _HandoffInventory:
    ledger: PluginRetirementSetLedger
    sets: tuple[int, ...]
    intents: tuple[int, ...]
    snapshot: PluginRetirementSetInventorySnapshotV1


_handoff: ContextVar[_HandoffInventory | None] = ContextVar(
    "retirement_handoff", default=None
)


@dataclass(frozen=True, slots=True)
class _SealedPlan:
    ledger: PluginRetirementSetLedger
    retirement_id: str
    sets: tuple[int, ...]
    intents: tuple[int, ...]
    replayed: _ReplayedRetirementSets


class _OutcomePageFull(Exception):
    """The exact plan remains open. Do not enter host settlement."""


@dataclass(slots=True)
class _OutcomeBudget:
    max_outcomes: int
    max_bytes: int
    expired: Callable[[], bool]
    written: int = 0
    written_bytes: int = 0
    required_bytes: int | None = None
    resumed: int = 0
    sealed: _SealedPlan | None = None
    binding: tuple[tuple[int, ...], str] | None = None
    owner_path: Path | None = None
    dependencies: tuple[Path, ...] = ()
    observed: tuple[tuple[int, ...], ...] = ()

    def batches(
        self, events: list[PluginRetirementSetEventV1],
    ) -> Iterator[list[PluginRetirementSetEventV1]]:
        # The indivisible legacy plan can take longer than the time slice.
        # Permit one batch to make progress even then. Both size caps are hard.
        offset = 0
        while offset < len(events):
            if self.written >= self.max_outcomes:
                raise _OutcomePageFull("outcomes")
            if self.written and self.expired():
                raise _OutcomePageFull("deadline")
            count = min(128, self.max_outcomes - self.written)
            size = 0
            batch: list[PluginRetirementSetEventV1] = []
            for event in events[offset : offset + count]:
                length = len(encode_jsonl_record(
                    event, record_codec=PLUGIN_RETIREMENT_SET_EVENT_CODEC,
                    format_profile=SORTED_UNICODE_JSONL_FORMAT,
                ))
                if self.written_bytes + size + length > self.max_bytes:
                    if batch:
                        break
                    self.required_bytes = length
                    raise _OutcomePageFull("bytes")
                batch.append(event)
                size += length
            yield batch
            # Only charge committed batches, never a failed lock acquisition.
            offset += len(batch)
            self.written += len(batch)
            self.written_bytes += size
        # Avoid a second inventory replay and the final host handoff if the
        # last append consumed the slice. A retry with no pending writes can
        # finish even when reconstructing the legacy plan takes a full slice.
        if self.expired():
            raise _OutcomePageFull("deadline")


class PluginRetirementSetLedger:
    """Durable, inert exact-owner retirement result aggregate."""

    def __init__(
        self,
        path: str | Path,
        *,
        retirement_intents: PluginRetirementIntentSourcePort,
        load_policy: JournalLoadPolicy | None = None,
    ) -> None:
        self._path = Path(path)
        self._retirement_intents = retirement_intents
        if self._path.resolve() == retirement_intents.path.resolve():
            raise ValueError("Retirement intent and set journals must be distinct")
        self._unlocked_durability = replace(DURABLE_LOCKED_JOURNAL, locking=False)
        self._load_policy = load_policy or JournalLoadPolicy(partial_tail="repair")

    @property
    def path(self) -> Path:
        return self._path

    def open_set(
        self, intent: PluginRetirementIntentV1
    ) -> PluginRetirementSetSnapshotV1:
        if not isinstance(intent, PluginRetirementIntentV1):
            raise TypeError("Plugin retirement intent is required")
        source = self._source_intents().get(intent.retirement_id)
        if source != intent:
            raise _corrupt(
                self._path,
                "Retirement set intent is not present in the intent journal",
            )
        with journal_file_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            replayed = self._load_and_replay_unlocked()
            existing = replayed.sets.get(intent.retirement_id)
            if existing is not None:
                if existing.intent != intent:
                    raise _conflict(self._path, "Retirement set intent was reused")
                return _snapshot_set(existing)
            event = PluginRetirementSetEventV1.opened(
                journal_revision=len(replayed.events) + 1,
                intent=intent,
            )
            with observe_append(self._path):
                self._append_unlocked(event)
            return PluginRetirementSetSnapshotV1(
                intent=intent,
                plan=None,
                latest_outcomes=(),
                state="collecting",
            )

    def commit_plan(
        self,
        plan: PluginOwnerRetirementPlanV1,
        *,
        budget: _OutcomeBudget | None = None,
    ) -> PluginRetirementSetSnapshotV1:
        if budget is not None:
            budget.sealed = None
        if not isinstance(plan, PluginOwnerRetirementPlanV1):
            raise TypeError("Plugin owner retirement plan is required")
        intents = _identity(self._retirement_intents.path) if budget else ()
        source = self._source_intents().get(plan.retirement_id)
        if source is None:
            raise _corrupt(
                self._path,
                "Retirement plan is not present in the intent journal",
            )
        with journal_file_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            replayed = self._load_and_replay_unlocked()
            current = replayed.sets.get(plan.retirement_id)
            if current is None:
                raise _transition_error(
                    self._path, "Retirement set must be opened before plan commit"
                )
            if current.intent != source:
                raise _corrupt(
                    self._path,
                    "Retirement set contradicts the retirement intent journal",
                )
            if current.plan is not None:
                if current.plan != plan:
                    raise _conflict(self._path, "Retirement plan was replaced")
                return _snapshot_set(current)
            event = PluginRetirementSetEventV1.plan_committed(
                journal_revision=len(replayed.events) + 1,
                plan=plan,
            )
            with observe_append(self._path):
                self._append_unlocked(event)
            if budget is not None and plan.targets:
                # This exact event was just committed under the set lock.
                # Reuse the validated replay once, including both retry maps.
                current.plan = plan
                replayed.events += (event,)
                budget.sealed = _SealedPlan(
                    self, plan.retirement_id, _identity(self._path), intents, replayed,
                )
            return PluginRetirementSetSnapshotV1(
                intent=current.intent,
                plan=plan,
                latest_outcomes=(),
                state="succeeded" if not plan.targets else "retiring",
            )

    def record_outcome(
        self,
        outcome: PluginOwnerRetirementOutcomeV1,
    ) -> PluginRetirementSetSnapshotV1:
        if not isinstance(outcome, PluginOwnerRetirementOutcomeV1):
            raise TypeError("Plugin owner retirement outcome is required")
        return self.record_outcomes((outcome,))

    def record_outcomes(
        self,
        outcomes: tuple[PluginOwnerRetirementOutcomeV1, ...],
        *,
        batch_progress: Callable[[], AbstractContextManager[None]] | None = None,
        budget: _OutcomeBudget | None = None,
    ) -> PluginRetirementSetSnapshotV1:
        """Validate a single plan's handoff once. Every durable prefix is retryable."""
        if budget is not None and batch_progress is None:
            raise ValueError("Outcome budgets require offline batch checkpoints")
        if not outcomes or any(
            not isinstance(item, PluginOwnerRetirementOutcomeV1) for item in outcomes
        ):
            raise TypeError("Plugin owner retirement outcomes are required")
        retirement_id = outcomes[0].retirement_id
        if any(item.retirement_id != retirement_id for item in outcomes):
            raise ValueError("Retirement batch must belong to one plan")
        sealed = budget.sealed if budget is not None else None
        if budget is not None:
            budget.sealed = None
        intents = _identity(self._retirement_intents.path) if batch_progress else ()
        source = self._source_intents().get(retirement_id)
        if source is None:
            raise _corrupt(
                self._path, "Retirement outcome is not present in the intent journal"
            )
        with journal_file_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            if sealed is None:
                replayed = self._load_and_replay_unlocked()
            elif (
                sealed.ledger is self and sealed.retirement_id == retirement_id
                and sealed.sets and sealed.sets == _identity(self._path)
                and sealed.intents and sealed.intents == intents
                and intents == _identity(self._retirement_intents.path)
            ):
                replayed = sealed.replayed
            else:
                raise _conflict(self._path, "Retirement sources changed after plan commit")
            current = replayed.sets.get(retirement_id)
            if current is None or current.plan is None:
                raise _transition_error(
                    self._path, "Owner retirement outcome requires a sealed plan"
                )
            if current.intent != source:
                raise _corrupt(
                    self._path,
                    "Retirement set contradicts the retirement intent journal",
                )
            targets = {target.target_id for target in current.plan.targets}
            pending: list[PluginRetirementSetEventV1] = []
            for item in outcomes:
                if self._repeat_outcome(replayed, item) is not None:
                    continue
                if item.target_id not in targets:
                    raise _transition_error(
                        self._path,
                        "Owner retirement outcome target is not in the sealed plan",
                    )
                previous = current.latest_by_target.get(item.target_id)
                if item.attempt != (1 if previous is None else previous.attempt + 1):
                    raise _transition_error(
                        self._path, "Owner retirement outcome attempt is not contiguous"
                    )
                if previous is not None and previous.disposition != "retryable_failure":
                    raise _transition_error(
                        self._path,
                        "Terminal owner retirement outcome cannot be retried",
                    )
                pending.append(
                    PluginRetirementSetEventV1.outcome_recorded(
                        journal_revision=len(replayed.events) + len(pending) + 1,
                        outcome=item,
                    )
                )
                current.latest_by_target[item.target_id] = item
                replayed.outcome_by_operation[
                    retirement_id, item.target_id, item.operation_id
                ] = item
                replayed.outcome_by_idempotency[
                    retirement_id, item.target_id, item.idempotency_key
                ] = item
            if batch_progress is None or not pending:
                for offset in range(0, len(pending), 128):
                    self._append_batch(pending[offset : offset + 128])
                return _snapshot_set(current)
            # The plan, attempts and journal revisions above were validated
            # once. Never carry them across a change by another writer.
            stamp = _identity(self._path)

        before = budget.written if budget else 0
        batches = (
            budget.batches(pending)
            if budget is not None
            else (pending[i : i + 128] for i in range(0, len(pending), 128))
        )
        try:
            for batch in batches:
                stamp = self._append_checked(batch, batch_progress, stamp, intents)
        except _OutcomePageFull:
            assert budget is not None
            start = budget.written - before
            if start < len(pending) and budget.binding is not None:
                self._save_pending(
                    pending, start, budget, stamp, intents,
                )
            raise
        return _snapshot_set(current)

    def _append_checked(
        self,
        batch: list[PluginRetirementSetEventV1],
        progress: Callable[[], AbstractContextManager[None]],
        stamp: tuple[int, ...],
        intents: tuple[int, ...],
        budget: _OutcomeBudget | None = None,
    ) -> tuple[int, ...]:
        with (
            progress(),
            journal_file_lock(
                self._path, "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=False,
            ),
        ):
            if (
                not stamp or not intents
                or _identity(self._path) != stamp
                or _identity(self._retirement_intents.path) != intents
                or (budget is not None and (
                    budget.observed != tuple(_identity(path) for path in budget.dependencies)
                    or budget.owner_path is None or budget.binding is None
                    or budget.binding[0] != _identity(budget.owner_path)
                ))
            ):
                raise _conflict(
                    self._path, "Retirement sources changed between batches"
                )
            self._append_batch(batch)
            return _identity(self._path)

    def _save_pending(
        self,
        pending: list[PluginRetirementSetEventV1],
        start: int,
        budget: _OutcomeBudget,
        stamp: tuple[int, ...],
        intents: tuple[int, ...],
    ) -> None:
        # Only after validating the entire plan, outside all foreground locks.
        # One disposable queue per journal, never an authorization to settle.
        with journal_index(
            self._path, self._retirement_intents.path, *budget.dependencies,
            schema=b"pending-outcomes-v1",
        ) as index:
            if index is None:
                return
            try:
                if (
                    budget.binding is None or budget.owner_path is None
                    or budget.binding[0] != _identity(budget.owner_path)
                ):
                    return
                index.db.execute("DELETE FROM entries")
                index.put("binding", "", budget.binding[1])
                for i in range(start, len(pending)):
                    event = pending[i]
                    index.put(
                        "pending", event.retirement_id, json.dumps(event.to_dict()),
                        event.journal_revision,
                    )
                index.checkpoint(
                    pending[start].journal_revision - 1,
                    expected_identities=(stamp, intents, *budget.observed),
                )
            except (sqlite3.Error, OSError):
                # The exact journal remains usable without a continuation.
                return

    def resume_pending_outcomes(
        self,
        intent: PluginRetirementIntentV1,
        budget: _OutcomeBudget,
        progress: Callable[[], AbstractContextManager[None]],
    ) -> None:
        """Write inert proof only. Fall through to full validation before release."""
        stamp = _identity(self._path)
        intents = _identity(self._retirement_intents.path)
        with journal_index(
            self._path, self._retirement_intents.path, *budget.dependencies,
            schema=b"pending-outcomes-v1", existing_only=True,
        ) as index:
            if index is None or not index.current:
                return
            revision = index.revision
            try:
                if budget.binding is None or index.get("binding", "") != [budget.binding[1]]:
                    return
            except (sqlite3.Error, OSError, ValueError):
                return
            try:
                while True:
                    try:
                        rows = index.db.execute(
                            "SELECT rev,payload FROM entries WHERE kind='pending' "
                            "AND key=? AND rev>? ORDER BY rev LIMIT ?",
                            (intent.retirement_id, revision,
                             max(1, min(128, budget.max_outcomes - budget.written))),
                        ).fetchall()
                        if not rows:
                            return
                        events: list[PluginRetirementSetEventV1] = []
                        for number, payload in rows:
                            event = PluginRetirementSetEventV1.from_dict(
                                decode_index_record(payload)
                            )
                            if (
                                event.outcome is None
                                or event.retirement_id != intent.retirement_id
                                or event.journal_revision != number
                                or number != revision + len(events) + 1
                            ):
                                return
                            events.append(event)
                    except (sqlite3.Error, ValueError, TypeError):
                        return
                    for batch in budget.batches(events):
                        stamp = self._append_checked(
                            batch, progress, stamp, intents, budget,
                        )
                        revision += len(batch)
                        budget.resumed += len(batch)
            finally:
                if revision != index.revision:
                    with suppress(sqlite3.Error, OSError):
                        index.db.execute(
                            "DELETE FROM entries WHERE kind='pending' AND key=? AND rev<=?",
                            (intent.retirement_id, revision),
                        )
                        index.checkpoint(
                            revision,
                            expected_identities=(stamp, intents, *budget.observed),
                        )

    def _append_batch(self, events: list[PluginRetirementSetEventV1]) -> None:
        with observe_append(self._path):
            append_jsonl_records(
                self._path,
                events,
                record_codec=PLUGIN_RETIREMENT_SET_EVENT_CODEC,
                format_profile=SORTED_UNICODE_JSONL_FORMAT,
                durability=self._unlocked_durability,
            )

    @contextmanager
    def handoff_inventory(self) -> Iterator[PluginRetirementSetInventorySnapshotV1]:
        """Validate immutable results before taking the foreground coordination lock."""
        sets = _identity(self._path)
        intents = _identity(self._retirement_intents.path)
        snapshot = self.snapshot()
        if (
            not sets
            or not intents
            or sets != _identity(self._path)
            or intents != _identity(self._retirement_intents.path)
        ):
            raise _conflict(self._path, "Retirement sources changed during handoff")
        token = _handoff.set(_HandoffInventory(self, sets, intents, snapshot))
        try:
            yield snapshot
        finally:
            _handoff.reset(token)

    def snapshot(self) -> PluginRetirementSetInventorySnapshotV1:
        with journal_file_read_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            captured = _handoff.get()
            if captured is not None and captured.ledger is self:
                if captured.sets != _identity(
                    self._path
                ) or captured.intents != _identity(self._retirement_intents.path):
                    raise _conflict(
                        self._path, "Retirement sources changed during handoff"
                    )
                return captured.snapshot
            replayed = self._load_and_replay_unlocked()
        self._validate_intent_sources(replayed)
        return PluginRetirementSetInventorySnapshotV1(
            journal_revision=len(replayed.events),
            sets=tuple(
                sorted(
                    (_snapshot_set(item) for item in replayed.sets.values()),
                    key=lambda item: item.intent.retirement_id,
                )
            ),
        )

    def events(self) -> tuple[PluginRetirementSetEventV1, ...]:
        with journal_file_read_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            replayed = self._load_and_replay_unlocked()
        self._validate_intent_sources(replayed)
        return replayed.events

    def _repeat_outcome(
        self,
        replayed: _ReplayedRetirementSets,
        outcome: PluginOwnerRetirementOutcomeV1,
    ) -> PluginOwnerRetirementOutcomeV1 | None:
        idempotency_identity = (
            outcome.retirement_id,
            outcome.target_id,
            outcome.idempotency_key,
        )
        by_idempotency = replayed.outcome_by_idempotency.get(idempotency_identity)
        if by_idempotency is not None:
            if by_idempotency != outcome:
                raise _conflict(
                    self._path, "Owner retirement idempotency key was reused"
                )
            return by_idempotency
        operation_identity = (
            outcome.retirement_id,
            outcome.target_id,
            outcome.operation_id,
        )
        by_operation = replayed.outcome_by_operation.get(operation_identity)
        if by_operation is not None:
            if by_operation != outcome:
                raise _conflict(self._path, "Owner retirement operation id was reused")
            return by_operation
        return None

    def _load_and_replay_unlocked(self) -> _ReplayedRetirementSets:
        if not self._path.exists():
            return _empty_replay()
        try:
            snapshot: JsonlSnapshot[None, PluginRetirementSetEventV1] = load_jsonl(
                self._path,
                record_codec=PLUGIN_RETIREMENT_SET_EVENT_CODEC,
                format_profile=SORTED_UNICODE_JSONL_FORMAT,
                durability=self._unlocked_durability,
                load_policy=self._load_policy,
            )
        except JournalFileError as exc:
            code = (
                exc.code
                if exc.code
                in {
                    "invalid_plugin_retirement_set_record",
                    "unsupported_plugin_retirement_set_record_version",
                }
                else "plugin_retirement_set_journal_corrupt"
            )
            raise PluginRetirementSetError(
                "Plugin retirement set journal cannot be decoded",
                code=code,
                path=self._path,
            ) from exc
        return _replay(snapshot.records, path=self._path)

    def _validate_intent_sources(self, replayed: _ReplayedRetirementSets) -> None:
        sources = self._source_intents()
        for retirement_id, current in replayed.sets.items():
            if sources.get(retirement_id) != current.intent:
                raise _corrupt(
                    self._path,
                    "Retirement set contradicts the retirement intent journal",
                )

    def _source_intents(self) -> dict[str, PluginRetirementIntentV1]:
        return {
            intent.retirement_id: intent
            for intent in self._retirement_intents.snapshot().intents
        }

    def _append_unlocked(self, event: PluginRetirementSetEventV1) -> None:
        append_jsonl_record(
            self._path,
            event,
            record_codec=PLUGIN_RETIREMENT_SET_EVENT_CODEC,
            format_profile=SORTED_UNICODE_JSONL_FORMAT,
            durability=self._unlocked_durability,
        )


def decode_plugin_retirement_set_capture(
    raw: str,
    *,
    path: Path,
    intents: PluginRetirementIntentSnapshotV1,
) -> PluginRetirementSetInventorySnapshotV1:
    """Replay frozen retirement-set bytes against frozen intent evidence."""

    if (
        not isinstance(raw, str)
        or not isinstance(path, Path)
        or not isinstance(intents, PluginRetirementIntentSnapshotV1)
    ):
        raise TypeError("Retirement set capture requires text, path, and intents")
    if raw and not raw.endswith("\n"):
        raise PluginRetirementSetError(
            "Retirement set capture is incomplete",
            code="plugin_retirement_set_journal_corrupt",
            path=path,
        )
    try:
        for line in raw.splitlines():
            if line.strip():
                json.loads(line, object_pairs_hook=_unique_capture_object)
        snapshot: JsonlSnapshot[None, PluginRetirementSetEventV1] = decode_jsonl(
            raw,
            target=path,
            record_codec=PLUGIN_RETIREMENT_SET_EVENT_CODEC,
            load_policy=JournalLoadPolicy(partial_tail="raise", create_lock=False),
        )
    except (JournalFileError, ValueError) as exc:
        raise PluginRetirementSetError(
            "Retirement set capture cannot be decoded",
            code="plugin_retirement_set_journal_corrupt",
            path=path,
        ) from exc
    replayed = _replay(snapshot.records, path=path)
    by_id = {intent.retirement_id: intent for intent in intents.intents}
    if any(
        by_id.get(retirement_id) != current.intent
        for retirement_id, current in replayed.sets.items()
    ):
        raise _corrupt(path, "Retirement set contradicts frozen intent evidence")
    return PluginRetirementSetInventorySnapshotV1(
        journal_revision=len(replayed.events),
        sets=tuple(
            sorted(
                (_snapshot_set(item) for item in replayed.sets.values()),
                key=lambda item: item.intent.retirement_id,
            )
        ),
    )


_unique_capture_object = _unique_json_object_hook(
    lambda: "Retirement set capture has duplicate JSON keys",
)


def owner_retirement_target_id(
    *,
    owner_reference: str,
    owner_generation_reference: str,
    retirement_handle: str,
    contribution_ids: tuple[str, ...],
) -> str:
    payload = StrictPluginJsonCodec.encode(
        {
            "contributionIds": list(contribution_ids),
            "ownerGenerationReference": owner_generation_reference,
            "ownerReference": owner_reference,
            "retirementHandle": retirement_handle,
        }
    )
    return sha256(b"plugin-owner-retirement-target-v1\0" + payload).hexdigest()


def owner_retirement_plan_id(
    *,
    retirement_id: str,
    owner_closure_reference: str,
    targets: tuple[PluginOwnerRetirementTargetV1, ...],
) -> str:
    payload = StrictPluginJsonCodec.encode(
        {
            "ownerClosureReference": owner_closure_reference,
            "retirementId": retirement_id,
            "targets": [target.to_dict() for target in targets],
        }
    )
    return sha256(b"plugin-owner-retirement-plan-v1\0" + payload).hexdigest()


def _empty_replay() -> _ReplayedRetirementSets:
    return _ReplayedRetirementSets(
        events=(),
        sets={},
        outcome_by_operation={},
        outcome_by_idempotency={},
    )


def _replay(
    events: tuple[PluginRetirementSetEventV1, ...],
    *,
    path: Path,
) -> _ReplayedRetirementSets:
    replayed = _empty_replay()
    targets: dict[str, set[str]] = {}
    for expected_revision, event in enumerate(events, start=1):
        if event.journal_revision != expected_revision:
            raise _corrupt(path, "Retirement set journal revision is not contiguous")
        retirement_id = event.retirement_id
        current = replayed.sets.get(retirement_id)
        if event.event_kind == "opened":
            if event.intent is None:
                raise _corrupt(path, "Retirement set open intent is missing")
            if current is not None:
                raise _corrupt(path, "Retirement set was opened twice")
            replayed.sets[retirement_id] = _MutableRetirementSet(
                intent=event.intent,
                plan=None,
                outcomes=[],
                latest_by_target={},
            )
            continue
        if current is None:
            raise _corrupt(path, "Retirement set event precedes open")
        if event.event_kind == "plan_committed":
            if event.plan is None:
                raise _corrupt(path, "Retirement set plan is missing")
            if current.plan is not None or current.outcomes:
                raise _corrupt(path, "Retirement set plan is not contiguous")
            targets[retirement_id] = {item.target_id for item in event.plan.targets}
            current.plan = event.plan
            continue
        outcome = event.outcome
        if outcome is None or current.plan is None:
            raise _corrupt(path, "Retirement outcome precedes its plan")
        if outcome.target_id not in targets[retirement_id]:
            raise _corrupt(path, "Retirement outcome target is outside its plan")
        operation_identity = (
            outcome.retirement_id,
            outcome.target_id,
            outcome.operation_id,
        )
        idempotency_identity = (
            outcome.retirement_id,
            outcome.target_id,
            outcome.idempotency_key,
        )
        if operation_identity in replayed.outcome_by_operation:
            raise _corrupt(path, "Owner retirement operation id is duplicated")
        if idempotency_identity in replayed.outcome_by_idempotency:
            raise _corrupt(path, "Owner retirement idempotency key is duplicated")
        previous = current.latest_by_target.get(outcome.target_id)
        expected_attempt = 1 if previous is None else previous.attempt + 1
        if outcome.attempt != expected_attempt:
            raise _corrupt(path, "Owner retirement attempt is not contiguous")
        if previous is not None and previous.disposition != "retryable_failure":
            raise _corrupt(path, "Terminal owner retirement outcome was retried")
        current.outcomes.append(outcome)
        current.latest_by_target[outcome.target_id] = outcome
        replayed.outcome_by_operation[operation_identity] = outcome
        replayed.outcome_by_idempotency[idempotency_identity] = outcome
    replayed.events = events
    return replayed


def _snapshot_set(current: _MutableRetirementSet) -> PluginRetirementSetSnapshotV1:
    latest = tuple(
        sorted(current.latest_by_target.values(), key=lambda item: item.target_id)
    )
    return PluginRetirementSetSnapshotV1(
        intent=current.intent,
        plan=current.plan,
        latest_outcomes=latest,
        state=_derive_state(current.plan, latest),
    )


def _derive_state(
    plan: PluginOwnerRetirementPlanV1 | None,
    latest_outcomes: tuple[PluginOwnerRetirementOutcomeV1, ...],
) -> PluginRetirementSetState:
    if plan is None:
        return "collecting"
    if any(outcome.disposition == "terminal_failure" for outcome in latest_outcomes):
        return "terminal_failure"
    if any(outcome.disposition == "retryable_failure" for outcome in latest_outcomes):
        return "retryable_failure"
    succeeded = {
        outcome.target_id
        for outcome in latest_outcomes
        if outcome.disposition == "succeeded"
    }
    if succeeded == {target.target_id for target in plan.targets}:
        return "succeeded"
    return "retiring"


def _wire_string(value: object, *, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _wire_integer(value: object, *, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    return value


def _wire_string_tuple(value: object, *, name: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a JSON array")
    return tuple(_wire_string(item, name=name) for item in value)


def _require_sorted_unique_nonempty_strings(
    values: tuple[str, ...], *, name: str, allow_empty: bool
) -> None:
    if not allow_empty and not values:
        raise ValueError(f"{name} must not be empty")
    if any(not isinstance(value, str) or not value for value in values):
        raise ValueError(f"{name} must contain non-empty strings")
    if values != tuple(sorted(values)) or len(values) != len(set(values)):
        raise ValueError(f"{name} must be sorted and unique")


def _require_result_code(value: str) -> None:
    _require_nonempty(value, name="owner retirement result code")
    if len(value) > 128 or any(
        character not in _RESULT_CODE_CHARACTERS for character in value
    ):
        raise ValueError("Owner retirement result code is not structural")


def _require_version(value: int, *, expected: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value != expected:
        raise ValueError("Unsupported Plugin retirement set record version")


def _invalid_record(message: str) -> PluginRetirementSetRecordCodecError:
    return PluginRetirementSetRecordCodecError(
        message,
        code="invalid_plugin_retirement_set_record",
    )


def _conflict(path: Path, message: str) -> PluginRetirementSetError:
    return PluginRetirementSetError(
        message,
        code="plugin_retirement_set_conflict",
        path=path,
    )


def _transition_error(path: Path, message: str) -> PluginRetirementSetError:
    return PluginRetirementSetError(
        message,
        code="invalid_plugin_retirement_set_transition",
        path=path,
    )


def _corrupt(path: Path, message: str) -> PluginRetirementSetError:
    return PluginRetirementSetError(
        message,
        code="plugin_retirement_set_journal_corrupt",
        path=path,
    )


__all__ = [
    "PLUGIN_OWNER_RETIREMENT_OUTCOME_VERSION",
    "PLUGIN_OWNER_RETIREMENT_PLAN_VERSION",
    "PLUGIN_OWNER_RETIREMENT_TARGET_VERSION",
    "PLUGIN_RETIREMENT_SET_EVENT_CODEC",
    "PLUGIN_RETIREMENT_SET_EVENT_VERSION",
    "PluginOwnerRetirementDisposition",
    "PluginOwnerRetirementOutcomeV1",
    "PluginOwnerRetirementPlanV1",
    "PluginOwnerRetirementTargetV1",
    "PluginRetirementIntentSourcePort",
    "PluginRetirementSetError",
    "PluginRetirementSetEventKind",
    "PluginRetirementSetEventV1",
    "PluginRetirementSetInventorySnapshotV1",
    "PluginRetirementSetLedger",
    "PluginRetirementSetRecordCodecError",
    "PluginRetirementSetSnapshotV1",
    "PluginRetirementSetState",
    "decode_plugin_retirement_set_capture",
    "owner_retirement_plan_id",
    "owner_retirement_target_id",
]


_PLUGINOWNERRETIREMENTTARGET_SCHEMA = RecordSchema.for_dataclass(
    PluginOwnerRetirementTargetV1,
    _wire_string,
    RecordField("contribution_ids", "contribution ids", _wire_string_tuple),
    RecordField("target_version", decoder=int),
    derive_labels=True,
)


_PLUGINOWNERRETIREMENTPLAN_SCHEMA = RecordSchema.for_dataclass(
    PluginOwnerRetirementPlanV1,
    _wire_string,
    RecordField(
        "targets",
        decoder=lambda value: tuple(
            (PluginOwnerRetirementTargetV1.from_dict(target) for target in value)
        ),
    ),
    RecordField("plan_version", decoder=int),
    derive_labels=True,
)


_PLUGINOWNERRETIREMENTOUTCOME_SCHEMA = RecordSchema.for_dataclass(
    PluginOwnerRetirementOutcomeV1,
    _wire_string,
    RecordField("attempt", "attempt", _wire_integer),
    RecordField("disposition", decoder=lambda value: value),
    RecordField("outcome_version", decoder=int),
    derive_labels=True,
)


_PLUGINRETIREMENTSETEVENT_SCHEMA = RecordSchema.for_dataclass(
    PluginRetirementSetEventV1,
    _wire_string,
    RecordField("journal_revision", "journal revision", _wire_integer),
    RecordField("event_kind", decoder=lambda value: value),
    RecordField(
        "intent",
        decoder=lambda value: (
            None if value is None else PluginRetirementIntentV1.from_dict(value)
        ),
    ),
    RecordField(
        "plan",
        decoder=lambda value: (
            None if value is None else PluginOwnerRetirementPlanV1.from_dict(value)
        ),
    ),
    RecordField(
        "outcome",
        decoder=lambda value: (
            None if value is None else PluginOwnerRetirementOutcomeV1.from_dict(value)
        ),
    ),
    RecordField("record_version", decoder=int),
    derive_labels=True,
)


_decode_document = partial(
    _record_document,
    invalid_record=_invalid_record,
    unsupported_version=lambda: PluginRetirementSetRecordCodecError(
        "Unsupported Plugin retirement set record version",
        code="unsupported_plugin_retirement_set_record_version",
    ),
)


@dataclass(frozen=True, init=False, repr=False, eq=False)
class RetirementCaptureFields:
    """Raw frozen capture inputs; no paths are opened and no authority is granted."""

    __slots__ = ()
    intents_raw: bytes
    sets_raw: bytes
    intents_path: Path
    sets_path: Path


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.retirement_sets"
)
