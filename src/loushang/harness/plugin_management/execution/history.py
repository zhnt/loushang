"""Operation journal replay and verification of already captured evidence."""

from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from loushang.foundation.json import _unique_json_object_hook
from loushang.harness.journal import (
    JournalFileError,
    JournalLoadPolicy,
    JsonlSnapshot,
    decode_jsonl,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PLUGIN_MANAGEMENT_OPERATION_JOURNAL_CODEC,
    PluginDesiredStateJournalTransition,
    PluginManagementOperationEvent,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PluginManagementCommand as PluginManagementCommand,
)
from loushang.harness.plugin_management.model.updates import (
    PluginDesiredStateUpdateTransitionV2,
)
from loushang.harness.plugin_management.state.retirement import (
    PluginRetirementError,
    decode_plugin_retirement_intent_capture,
    retirement_intent_for_transition,
)
from loushang.harness.plugin_management.state.retirement_sets import (
    PluginRetirementSetError,
    RetirementCaptureFields,
    decode_plugin_retirement_set_capture,
)
from loushang.harness.sdk_surface import _restore_module_identities


class PluginManagementError(RuntimeError):
    """Fail-closed management-command error with a stable code."""

    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


@dataclass(slots=True)
class _ReplayedOperations:
    events: tuple[PluginManagementOperationEvent, ...]
    latest_by_operation: dict[str, PluginManagementOperationEvent]
    operation_by_idempotency: dict[str, str]
    accepted_journal_revision: dict[str, int]
    verified_absent_operation: str | None = None


def _empty_replay() -> _ReplayedOperations:
    return _ReplayedOperations(
        events=(),
        latest_by_operation={},
        operation_by_idempotency={},
        accepted_journal_revision={},
    )


def _replay(
    events: tuple[PluginManagementOperationEvent, ...],
    *,
    path: Path,
) -> _ReplayedOperations:
    replayed = _empty_replay()
    for expected_journal_revision, event in enumerate(events, start=1):
        command = event.command
        operation_id = command.operation_id
        if event.journal_revision != expected_journal_revision:
            raise _corrupt(path, "Plugin management journal revision is not contiguous")
        previous = replayed.latest_by_operation.get(operation_id)
        if previous is None:
            if event.status != "accepted":
                raise _corrupt(path, "Plugin management operation must begin accepted")
            existing_operation = replayed.operation_by_idempotency.get(
                command.idempotency_key
            )
            if existing_operation is not None:
                raise _corrupt(
                    path,
                    "Plugin management idempotency key belongs to two operations",
                )
            replayed.operation_by_idempotency[command.idempotency_key] = operation_id
            replayed.accepted_journal_revision[operation_id] = event.journal_revision
        else:
            if event.command != previous.command:
                raise _corrupt(
                    path, "Plugin management command changed during operation"
                )
            if previous.status == "terminal":
                raise _corrupt(
                    path, "Plugin management operation continued after terminal"
                )
            if event.operation_revision != previous.operation_revision + 1:
                raise _corrupt(
                    path, "Plugin management operation state is not contiguous"
                )
        replayed.latest_by_operation[operation_id] = event
    replayed.events = events
    return replayed


def decode_plugin_management_operation_capture(
    raw: str, *, path: Path
) -> tuple[PluginManagementOperationEvent, ...]:
    """Replay captured operation bytes without opening or repairing their source."""

    if not isinstance(raw, str) or not isinstance(path, Path):
        raise TypeError("Plugin management operation capture requires text and path")
    if raw and not raw.endswith("\n"):
        raise PluginManagementError(
            "Plugin management operation capture is incomplete",
            code="plugin_management_journal_corrupt",
            path=path,
        )
    try:
        for line in raw.splitlines():
            if line.strip():
                json.loads(line, object_pairs_hook=_unique_operation_json_object)
        snapshot: JsonlSnapshot[None, PluginManagementOperationEvent] = decode_jsonl(
            raw,
            target=path,
            record_codec=PLUGIN_MANAGEMENT_OPERATION_JOURNAL_CODEC,
            load_policy=JournalLoadPolicy(partial_tail="raise", create_lock=False),
        )
    except (JournalFileError, ValueError) as exc:
        raise PluginManagementError(
            "Plugin management operation capture cannot be decoded",
            code="plugin_management_journal_corrupt",
            path=path,
        ) from exc
    replayed = _replay(snapshot.records, path=path)
    return tuple(
        sorted(
            replayed.latest_by_operation.values(),
            key=lambda event: replayed.accepted_journal_revision[
                event.command.operation_id
            ],
        )
    )


_unique_operation_json_object = _unique_json_object_hook(
    lambda: "Plugin management operation capture has duplicate keys",
)


def _corrupt(path: Path, message: str) -> PluginManagementError:
    return PluginManagementError(
        message,
        code="plugin_management_journal_corrupt",
        path=path,
    )


def _retirement_corrupt(path: Path, message: str) -> PluginRetirementError:
    return PluginRetirementError(
        message,
        code="plugin_retirement_journal_corrupt",
        path=path,
    )


def _retirement_set_corrupt(path: Path, message: str) -> PluginRetirementSetError:
    return PluginRetirementSetError(
        message,
        code="plugin_retirement_set_journal_corrupt",
        path=path,
    )


def inspect_settled_management_capture(
    raw: bytes,
    *,
    path: Path,
    desired_transitions: tuple[PluginDesiredStateJournalTransition, ...],
    retirements: RetirementCaptureFields | None,
    maximum_bytes: int,
    error_type: type[Exception],
    label: str,
) -> tuple[str, tuple[str, ...]]:
    """Join frozen operation, Desired and retirement captures without opening IO.

    Input quota and Product admission are supplied by the caller. Existing
    decoders retain sole replay ownership; this proof adds no journal or writer.
    """
    if (
        not isinstance(raw, bytes)
        or len(raw) > maximum_bytes
        or not isinstance(path, Path)
    ):
        raise error_type(f"{label} management operation evidence is invalid")
    try:
        latest = decode_plugin_management_operation_capture(
            raw.decode("utf-8"), path=path
        )
    except (UnicodeError, PluginManagementError) as exc:
        raise error_type(f"{label} management operation journal is invalid") from exc
    by_operation = {
        transition.mutation.operation_id: transition
        for transition in desired_transitions
    }
    terminal = {event.command.operation_id: event for event in latest}
    for event in latest:
        if event.status != "terminal" or event.result is None:
            raise error_type(f"{label} management operation is unsettled")
        expected = by_operation.get(event.command.operation_id)
        committed = event.result.disposition in {"succeeded", "restart_required"}
        if (committed and event.result.transition != expected) or (
            not committed and expected is not None
        ):
            raise error_type(f"{label} management operation differs from Desired state")
        if event.result.disposition == "restart_required" and not isinstance(
            expected, PluginDesiredStateUpdateTransitionV2
        ):
            raise error_type(f"{label} management restart is not an update")
    for operation_id in by_operation:
        if operation_id not in terminal:
            raise error_type(f"{label} Desired transition has no management operation")
    updates = tuple(
        transition
        for transition in desired_transitions
        if isinstance(transition, PluginDesiredStateUpdateTransitionV2)
    )
    for transition in updates:
        update_event = terminal.get(transition.mutation.operation_id)
        if (
            update_event is None
            or update_event.status != "terminal"
            or update_event.result is None
            or update_event.result.disposition
            != (
                "restart_required"
                if retirement_intent_for_transition(transition) is not None
                else "succeeded"
            )
            or update_event.result.transition != transition
        ):
            raise error_type(
                f"{label} Desired update has no settled management operation"
            )
    expected_retirements = {
        intent.retirement_id: intent
        for transition in desired_transitions
        if (intent := retirement_intent_for_transition(transition)) is not None
    }
    if retirements is None:
        if expected_retirements:
            raise error_type(f"{label} management retirement evidence is required")
    else:
        if (
            not expected_retirements
            or not isinstance(retirements.intents_raw, bytes)
            or not isinstance(retirements.sets_raw, bytes)
            or len(retirements.intents_raw) > maximum_bytes
            or len(retirements.sets_raw) > maximum_bytes
            or not isinstance(retirements.intents_path, Path)
            or not isinstance(retirements.sets_path, Path)
        ):
            raise error_type(f"{label} retirement capture is invalid")
        try:
            intents = decode_plugin_retirement_intent_capture(
                retirements.intents_raw.decode("utf-8"),
                path=retirements.intents_path,
            )
            sets = decode_plugin_retirement_set_capture(
                retirements.sets_raw.decode("utf-8"),
                path=retirements.sets_path,
                intents=intents,
            )
        except (UnicodeError, PluginRetirementError, PluginRetirementSetError) as exc:
            raise error_type(f"{label} retirement journals are invalid") from exc
        if (
            {item.retirement_id: item for item in intents.intents}
            != expected_retirements
            or {item.intent.retirement_id for item in sets.sets}
            != set(expected_retirements)
            or any(
                item.state != "succeeded"
                or item.plan is None
                or not item.plan.targets
                or len(item.latest_outcomes) != len(item.plan.targets)
                or any(
                    outcome.disposition != "succeeded"
                    for outcome in item.latest_outcomes
                )
                for item in sets.sets
            )
        ):
            raise error_type(f"{label} retirement evidence is not fully settled")
    return sha256(raw).hexdigest(), tuple(
        sorted(item.mutation.operation_id for item in updates)
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.service"
)
