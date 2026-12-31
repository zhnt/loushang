"""Session-scoped message bookmark helpers over append-only annotations."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.ai.types import AssistantMessage, UserMessage
from loushang.harness.transcript.interaction import (
    assistant_message_text,
    user_message_text,
)
from loushang.harness.transcript.kinds import RECORD_ANNOTATION_PATCH_KIND
from loushang.harness.transcript.profile import is_restore_receipt
from loushang.harness.transcript.types import (
    AgentTranscriptRecord,
    RecordAnnotationPatch,
)

BOOKMARK_NAMESPACE = "user.bookmark"


class TranscriptRevisionConflict(RuntimeError):
    """The caller's expected transcript revision is stale."""

    def __init__(self, current_revision: int) -> None:
        super().__init__(f"transcript revision changed: {current_revision}")
        self.current_revision = current_revision


def bookmark_patch(record: object) -> RecordAnnotationPatch | None:
    if getattr(record, "kind", None) != RECORD_ANNOTATION_PATCH_KIND:
        return None
    payload = getattr(record, "payload", None)
    if not isinstance(payload, RecordAnnotationPatch):
        return None
    if payload.namespace != BOOKMARK_NAMESPACE:
        return None
    return payload


def is_bookmark_record(record: object) -> bool:
    return bookmark_patch(record) is not None


def resolve_agent_transcript_leaf(
    records: Sequence[AgentTranscriptRecord],
) -> str | None:
    """Resolve the real leaf, ignoring trailing bookmark annotation records."""

    if not records:
        return None
    if not is_bookmark_record(records[-1]):
        return records[-1].record_id
    by_id = {record.record_id: record for record in records}
    candidate_id: str | None = records[-1].record_id
    seen: set[str] = set()
    while candidate_id is not None and candidate_id not in seen:
        seen.add(candidate_id)
        record = by_id.get(candidate_id)
        if record is None:
            return None
        if not is_bookmark_record(record):
            return record.record_id
        candidate_id = record.parent_id
    return None


def valid_bookmark_target(record: object) -> bool:
    if record is None or is_bookmark_record(record):
        return False
    if getattr(record, "kind", None) == RECORD_ANNOTATION_PATCH_KIND:
        return False
    if is_restore_receipt(record):  # type: ignore[arg-type]
        return False
    payload = getattr(record, "payload", None)
    return isinstance(payload, (UserMessage, AssistantMessage))


def bookmark_target_text(record: object) -> str:
    payload = getattr(record, "payload", None)
    if isinstance(payload, UserMessage):
        return user_message_text(payload)
    if isinstance(payload, AssistantMessage):
        return assistant_message_text(payload) or ""
    return ""


def build_bookmark_index(
    records: Sequence[AgentTranscriptRecord],
) -> dict[str, str]:
    index: dict[str, str] = {}
    for record in records:
        patch = bookmark_patch(record)
        if patch is None:
            continue
        if patch.operation == "set" and isinstance(patch.value, str):
            if patch.target_record_id in index:
                del index[patch.target_record_id]
            index[patch.target_record_id] = patch.value
        elif patch.operation == "remove":
            index.pop(patch.target_record_id, None)
    return index


__all__ = [
    "BOOKMARK_NAMESPACE",
    "TranscriptRevisionConflict",
    "bookmark_patch",
    "bookmark_target_text",
    "build_bookmark_index",
    "is_bookmark_record",
    "resolve_agent_transcript_leaf",
    "valid_bookmark_target",
]
