"""Shared bookmark query, JSON-byte budgeting and cursor logic."""

from __future__ import annotations

import hashlib
import json
import unicodedata
from collections.abc import Mapping

from loushang.harness.transcript.bookmarks import (
    bookmark_target_text,
    valid_bookmark_target,
)

# Stay below the 16 KiB Session command result ceiling so the encoded
# envelope (command/status/v/op/revision/...) always fits.
MAX_RESULT_BYTES = 11_500


def _encoded_size(value: object) -> int:
    return len(json.dumps(value, ensure_ascii=False).encode("utf-8"))


def _json_text_bytes(text: str) -> int:
    """UTF-8 size of ``text`` as it appears inside a JSON string."""

    return len(json.dumps(text, ensure_ascii=False).encode("utf-8")) - 2


def _match_key(value: str) -> str:
    """Fold width/case and canonical equivalence without altering stored text."""

    return unicodedata.normalize("NFC", value).casefold()


def query_fingerprint(query: str) -> str:
    return hashlib.sha256(query.encode("utf-8")).hexdigest()[:16]


def _cursor_token(
    op: str, revision: int, scope: str, offset: int, query: str
) -> str:
    return f"{op}:{revision}:{scope}:{offset}:{query_fingerprint(query)}"


def _parse_cursor(token: object) -> tuple[str, int, str, int, str] | None:
    if not isinstance(token, str):
        return None
    parts = token.split(":")
    if len(parts) != 5:
        return None
    op, revision, scope, offset, query_hash = parts
    try:
        revision_int = int(revision)
        offset_int = int(offset)
    except ValueError:
        return None
    if revision_int < 0 or offset_int < 0:
        return None
    return op, revision_int, scope, offset_int, query_hash


def bookmark_list_result(
    bookmarks: Mapping[str, str],
    get_record,
    *,
    revision: int,
    payload: Mapping[str, object],
) -> dict[str, object]:
    query = payload.get("query")
    needle = _match_key(query.strip()) if isinstance(query, str) else ""
    cursor = payload.get("cursor")
    offset = 0
    if cursor is not None:
        parsed = _parse_cursor(cursor)
        if parsed is None:
            raise ValueError("invalid bookmark cursor")
        op, cursor_revision, scope, cursor_offset, query_hash = parsed
        if (
            op != "list"
            or cursor_revision != revision
            or scope != ""
            or query_hash != query_fingerprint(needle)
        ):
            return {
                "v": 1,
                "op": "list",
                "status": "error",
                "error": "bookmark_conflict",
                "revision": revision,
            }
        offset = cursor_offset

    candidates: list[dict[str, object]] = []
    for record_id, name in bookmarks.items():
        record = get_record(record_id)
        if not valid_bookmark_target(record):
            continue
        text = bookmark_target_text(record)
        if needle and needle not in _match_key(name) and needle not in _match_key(text):
            continue
        candidates.append(
            {
                "recordId": record_id,
                "name": name,
                "role": "user"
                if getattr(record.payload, "role", None) == "user"
                else "assistant",
                "text": text,
            }
        )

    items: list[dict[str, object]] = []
    for item in candidates[offset:]:
        candidate = {
            "v": 1,
            "op": "list",
            "revision": revision,
            "bookmarks": [*items, item],
            "complete": False,
            "next": _cursor_token(
                "list", revision, "", offset + len(candidates), needle
            ),
        }
        if _encoded_size(candidate) <= MAX_RESULT_BYTES:
            items.append(item)
            continue
        if items:
            break
        # A single oversized bookmark still returns one bounded row; show
        # carries the lossless original text.
        trimmed = _fit_list_item(item, revision, needle, len(candidates))
        items.append(trimmed)
    next_offset = offset + len(items)
    complete = next_offset >= len(candidates)
    result: dict[str, object] = {
        "v": 1,
        "op": "list",
        "revision": revision,
        "bookmarks": items,
        "complete": complete,
    }
    if not complete:
        result["next"] = _cursor_token("list", revision, "", next_offset, needle)
    return result


def _fit_list_item(
    item: dict[str, object], revision: int, needle: str, candidate_count: int
) -> dict[str, object]:
    """Shrink only the preview text so one list row fits the JSON budget."""

    text = item["text"]
    assert isinstance(text, str)
    trimmed = dict(item)
    trimmed["textTruncated"] = True
    # Envelope with a worst-case continuation cursor and empty text.
    envelope: dict[str, object] = {
        "v": 1,
        "op": "list",
        "revision": revision,
        "bookmarks": [trimmed],
        "complete": False,
        "next": _cursor_token("list", revision, "", candidate_count, needle),
    }
    trimmed["text"] = ""
    budget = MAX_RESULT_BYTES - _encoded_size(envelope)
    end = 0
    while end < len(text):
        char_bytes = _json_text_bytes(text[end])
        if char_bytes > budget:
            break
        budget -= char_bytes
        end += 1
    trimmed["text"] = text[:end]
    return trimmed


def bookmark_show_result(
    bookmarks: Mapping[str, str],
    get_record,
    get_path,
    get_children,
    *,
    revision: int,
    record_id: str,
    payload: Mapping[str, object],
    active_path=None,
) -> dict[str, object]:
    record = get_record(record_id)
    if record is None or not valid_bookmark_target(record):
        raise ValueError("invalid bookmark target")
    cursor = payload.get("cursor")
    offset = 0
    if cursor is not None:
        parsed = _parse_cursor(cursor)
        if parsed is None:
            raise ValueError("invalid bookmark cursor")
        op, cursor_revision, scope, cursor_offset, query_hash = parsed
        if (
            op != "show"
            or cursor_revision != revision
            or scope != record_id
            or query_hash != query_fingerprint("")
        ):
            return {
                "v": 1,
                "op": "show",
                "status": "error",
                "error": "bookmark_conflict",
                "revision": revision,
            }
        offset = cursor_offset

    name = bookmarks.get(record_id)
    role = "user" if getattr(record.payload, "role", None) == "user" else "assistant"
    path = list(get_path(record_id))
    visible = [row for row in path if valid_bookmark_target(row)]
    index = next(
        (i for i, row in enumerate(visible) if row.record_id == record_id),
        len(visible) - 1,
    )
    previous = visible[index - 1] if index > 0 else None
    following = None
    branch = list(active_path) if active_path is not None else []
    branch_ids = {row.record_id for row in branch}
    if record_id in branch_ids:
        ordered = [row for row in branch if valid_bookmark_target(row)]
        position = next(
            (i for i, row in enumerate(ordered) if row.record_id == record_id), -1
        )
        if position >= 0 and position + 1 < len(ordered):
            following = ordered[position + 1]
    else:
        # Off the active branch the forward continuation is ambiguous; never
        # jump across a fork to an unrelated visible message.
        following = None

    full_text = bookmark_target_text(record)
    result: dict[str, object] = {
        "v": 1,
        "op": "show",
        "revision": revision,
        "bookmark": (
            {"recordId": record_id, "name": name} if name is not None else None
        ),
        "record": {"recordId": record_id, "role": role, "text": ""},
        "textOffset": offset,
        "textComplete": True,
        "previous": (
            None
            if previous is None
            else {
                "recordId": previous.record_id,
                "text": bookmark_target_text(previous)[:200],
            }
        ),
        "next": (
            None
            if following is None
            else {
                "recordId": following.record_id,
                "text": bookmark_target_text(following)[:200],
            }
        ),
    }
    # Reserve room for the optional nextText cursor field at maximum offset digits.
    worst = dict(result)
    worst["nextText"] = _cursor_token(
        "show", revision, record_id, len(full_text), ""
    )
    budget = MAX_RESULT_BYTES - _encoded_size(worst)
    end = offset
    while end < len(full_text):
        char_bytes = _json_text_bytes(full_text[end])
        if char_bytes > budget:
            break
        budget -= char_bytes
        end += 1
    if end == offset and offset < len(full_text):
        # A single code point never exceeds the budget, but keep progress safe.
        end = offset + 1
    result["record"] = {
        "recordId": record_id,
        "role": role,
        "text": full_text[offset:end],
    }
    result["textOffset"] = offset
    result["textComplete"] = end >= len(full_text)
    if not result["textComplete"]:
        result["nextText"] = _cursor_token("show", revision, record_id, end, "")
    return result
