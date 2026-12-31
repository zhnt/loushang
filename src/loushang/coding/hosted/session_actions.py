"""Session-owned actions shared by the native, Web and terminal Hosted clients."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import secrets
import unicodedata
from collections.abc import Iterable
from typing import Literal

from loushang.ai.types import UserMessage
from loushang.harness.commands import CommandCatalog, CommandDescriptor
from loushang.harness.session.agent_product import AgentProductSession
from loushang.harness.transcript.bookmark_query import (
    bookmark_list_result,
    bookmark_show_result,
)
from loushang.harness.transcript.bookmarks import TranscriptRevisionConflict
from loushang.harness.transcript.interaction import (
    readonly_transcript_history_text,
    user_message_text,
)
from loushang.harness.transcript.profile import is_restore_receipt
from loushang.harness.transcript.types import AgentTranscriptRecord

from .catalog import _OwnedHostedTranscript
from .session_files import SessionFiles


def _bookmark_operation(args: str) -> str | None:
    if not args.strip():
        return "list"
    try:
        payload = json.loads(args)
    except (TypeError, ValueError):
        return None
    if not isinstance(payload, dict) or payload.get("v") != 1:
        return None
    op = payload.get("op")
    return op if op in {"list", "show", "set", "remove"} else None


def _bookmark_name(value: object) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("invalid bookmark name")
    if any(
        unicodedata.category(char) in {"Cc", "Cf", "Zl", "Zp"}
        for char in value
    ):
        raise ValueError("invalid bookmark name")
    normalized = value.strip()
    if len(normalized) > 80:
        raise ValueError("bookmark name too long")
    return normalized


def _preview(text: str, limit: int) -> str:
    """Bound the UTF-8 result without splitting a code point."""
    clean = text.replace("\x00", "")
    raw = clean.encode()
    return clean if len(raw) <= limit else raw[:limit - 3].decode(errors="ignore") + "…"


def _history_text(record: AgentTranscriptRecord | None) -> str | None:
    """Direct IDs have the same visibility as the Hosted history picker."""
    if record is None or is_restore_receipt(record):
        return None
    return readonly_transcript_history_text([record])


def _draft_page(session: AgentProductSession, args: str) -> dict[str, object]:
    """Read only the original visible user text, even after the active leaf moved."""
    _, start, digest, target = args.split(":", 3)
    record = session.session_manager.get_entry(target)
    if record is None or not isinstance(record.payload, UserMessage) or not _history_text(record):
        raise ValueError("unavailable draft")
    raw = user_message_text(record.payload).encode()
    offset = int(start)
    if not 0 <= offset < len(raw) or offset % 8192 or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("invalid draft page")
    return {"offset": offset, "chunk": base64.b64encode(raw[offset:offset + 8192]).decode("ascii")}


def history_page(
    records: Iterable[AgentTranscriptRecord], active: set[str], name: str, args: str,
) -> dict[str, object]:
    """Use the same record IDs and paging for live and detached history."""
    if args and (not args.startswith("page:") or not args[5:].isdecimal()):
        raise ValueError("expected a page offset")
    offset = int(args[5:]) if args else 0
    if offset < 0:
        raise ValueError("invalid offset")
    parents: dict[str, str | None] = {}
    rows = []
    for record in records:
        parent = parents.get(record.parent_id) if record.parent_id else None
        text = _history_text(record)
        if not text or (
            name == "branch" and getattr(record.payload, "role", None) != "user"
        ):
            parents[record.record_id] = parent
            continue
        parents[record.record_id] = record.record_id
        rows.append(
            {
                "id": record.record_id,
                "parent": parent,
                "text": _preview(text, 200),
                "active": record.record_id in active,
            }
        )
    rows.reverse()
    end = offset + 12
    return {"nodes": rows[offset:end], "next": end if end < len(rows) else None}

class CodingSessionActions:
    """Keep transfer and transient-answer handles local to a single live Session."""

    def __init__(self, session: AgentProductSession) -> None:
        self._session = session
        self.files = SessionFiles()
        self.answer: asyncio.Task[str] | None = None
        self.answer_id = ""

    async def close(self) -> None:
        self.files.clear()
        if self.answer is not None:
            self.answer.cancel()
            await asyncio.gather(self.answer, return_exceptions=True)

    def extend(self, catalog: CommandCatalog) -> CommandCatalog:
        extra = (
            ("btw", "Ask a temporary question"),
            ("shell", "Run a command outside the model context (!)"),
            ("shell-context", "Run a command in the model context (!!)"),
            ("bookmark", "Mark, rename, remove, list or show message bookmarks"),
        )
        return CommandCatalog(
            [
                *catalog.commands(),
                *(
                    CommandDescriptor(name, description, "builtin")
                    for name, description in extra
                    if catalog.lookup(name) is None
                ),
            ]
        )

    def mode(self, name: str, args: str) -> Literal["read", "session"] | None:
        if name == "bookmark":
            op = _bookmark_operation(args)
            if op in {"list", "show"}:
                return "read"
            if op in {"set", "remove"}:
                return "session"
            return None
        if name in {"branch", "tree"} and (not args or args.startswith("page:")):
            return "read"
        if name == "btw" or (name == "tree" and args.startswith("draft-v1:")):
            return "read"
        if name in {
            "fork",
            "clone",
            "branch",
            "tree",
            "import",
            "export",
            "shell",
            "shell-context",
        }:
            return "session"
        return None

    def control(self, name: str, args: str) -> dict[str, object]:
        if name == "archive":
            return self.files.exchange(args)
        if name == "aside":
            return self._poll_answer(args)
        raise ValueError("unknown control")

    def _poll_answer(self, args: str) -> dict[str, object]:
        action, token = args.split()
        if token != self.answer_id or self.answer is None:
            raise ValueError("expired answer")
        if action == "cancel":
            self.answer.cancel()
            return {"cancelled": True}
        if action != "get":
            raise ValueError("invalid question action")
        if not self.answer.done():
            return {"pending": True}
        if self.answer.cancelled() or self.answer.exception() is not None:
            return {"failed": True}
        return {"answer": self.answer.result()}

    async def _ask(self, question: str) -> str:
        async with asyncio.timeout(180):
            answer = await self._session.ask_side_question(question)
        return _preview(answer.text, 4800)

    def _tree(self, name: str, args: str) -> dict[str, object]:
        """Use canonical record IDs, retaining parent links across hidden system records."""
        manager = self._session.session_manager
        active = {row.record_id for row in manager.get_branch()}
        return history_page(manager.get_entries(), active, name, args)

    async def _bookmark(self, args: str) -> dict[str, object]:
        session = self._session
        manager = session.session_manager
        if not args.strip():
            payload: dict[str, object] = {}
        else:
            parsed = json.loads(args)
            if not isinstance(parsed, dict) or parsed.get("v") != 1:
                raise ValueError("invalid bookmark payload")
            payload = parsed
        op = payload.get("op")
        if op == "list":
            return bookmark_list_result(
                manager.get_bookmarks(),
                manager.get_entry,
                revision=manager.revision,
                payload=payload,
            )
        record_id = payload.get("recordId")
        if not isinstance(record_id, str) or not record_id:
            raise ValueError("missing bookmark record id")
        if op == "show":
            return bookmark_show_result(
                manager.get_bookmarks(),
                manager.get_entry,
                manager.get_branch,
                manager.get_children,
                revision=manager.revision,
                record_id=record_id,
                payload=payload,
                active_path=manager.get_branch(),
            )
        expected = payload.get("expectedRevision")
        if type(expected) is not int or expected < 0:
            raise ValueError("missing bookmark revision")
        if op == "set":
            name = _bookmark_name(payload.get("name"))
            try:
                await manager.set_bookmark(record_id, name, expected_revision=expected)
            except TranscriptRevisionConflict as conflict:
                return {
                    "v": 1,
                    "op": "set",
                    "status": "error",
                    "error": "bookmark_conflict",
                    "revision": conflict.current_revision,
                }
            return {
                "v": 1,
                "op": "set",
                "revision": manager.revision,
                "bookmark": {"recordId": record_id, "name": name},
            }
        if op == "remove":
            try:
                await manager.remove_bookmark(record_id, expected_revision=expected)
            except TranscriptRevisionConflict as conflict:
                return {
                    "v": 1,
                    "op": "remove",
                    "status": "error",
                    "error": "bookmark_conflict",
                    "revision": conflict.current_revision,
                }
            return {"v": 1, "op": "remove", "revision": manager.revision, "recordId": record_id}
        raise ValueError("invalid bookmark operation")

    async def dispatch(self, name: str, args: str) -> dict[str, object]:
        try:
            data = await self._action(name, args.strip())
            return {"command": name, "status": "ok", **data}
        except (ValueError, KeyError, OSError, RuntimeError):
            return {
                "command": name,
                "status": "error",
                "message": "operation_unavailable",
            }

    async def _action(self, name: str, args: str) -> dict[str, object]:
        session = self._session
        manager = session.session_manager
        if name == "btw":
            if not args or (self.answer is not None and not self.answer.done()):
                raise ValueError("question unavailable")
            # Don't hold the control channel while the parent awaits an approval.
            self.answer_id = secrets.token_hex(16)
            self.answer = asyncio.create_task(self._ask(args))
            self.answer.add_done_callback(
                lambda task: None if task.cancelled() else task.exception()
            )
            return {"questionId": self.answer_id}
        if name in {"shell", "shell-context"}:
            if not args:
                raise ValueError("empty command")
            result = await session.execute_direct_command(args, exclude_from_context=name == "shell")
            output = str(result.get("output", ""))
            preview = _preview(output, 4800)
            return {
                "output": preview,
                "exitCode": result.get("exit_code"),
                "truncated": bool(result.get("truncated")) or preview != output,
            }
        if name == "export":
            return self.files.export(session, args or "html")
        if name == "bookmark":
            return await self._bookmark(args)
        if name == "tree" and args.startswith("draft-v1:"):
            return _draft_page(session, args)
        if name in {"branch", "tree"} and self.mode(name, args) == "read":
            return self._tree(name, args)
        draft = ""
        draft_source = args
        if name == "tree":
            if not _history_text(manager.get_entry(args)):
                raise ValueError("unknown tree node")
            plan = session._composition.navigation_runtime.prepare(args)
            if plan is None:
                return {"selected": args}
            # A resumed runtime is authorized only on paths containing its
            # committed input. Moving above it requires a separately admitted
            # sibling. Never detach the live runtime from its activation proof.
            publication = getattr(session, "_resume_publication", None)
            if publication is None or any(
                row.record_id == publication.input_record_id
                for row in manager.get_branch(plan.new_leaf_id)
            ):
                change = await session.navigate_tree(args)
                if change.cancelled or change.aborted:
                    raise ValueError("navigation cancelled")
                return {"selected": args, "draft": change.editor_text or ""}
            leaf = plan.new_leaf_id
            if leaf and args == publication.input_record_id:
                # The activation attempt and its input must stay together.
                attempt = manager.get_entry(leaf)
                leaf = attempt.parent_id if attempt else None
            if not leaf:
                raise ValueError("missing branch point")
            draft = plan.editor_text or ""
            args = leaf
        if name == "import":
            sibling = await self.files.restore(manager, args)
        else:
            leaf = args or manager.get_leaf_id()
            if not leaf or (entry := manager.get_entry(leaf)) is None:
                raise ValueError("unknown branch point")
            if name == "branch" and (not _history_text(entry) or getattr(entry.payload, "role", None) != "user"):
                raise ValueError("expected user message")
            sibling = (
                await manager.create_sibling(leaf)
                if isinstance(manager, _OwnedHostedTranscript)
                else await manager.fork(leaf)
            )
        try:
            header = sibling.get_header()
            result_data: dict[str, object] = {
                "createdSessionId": header.conversation_id
            }
            hosted = header.metadata.get("coding.hosted")
            if draft:
                result_data.update(draft=draft, draftSource=draft_source)
            if isinstance(hosted, dict):
                result_data["createdContinuityId"] = hosted["continuityId"]
            return result_data
        finally:
            await sibling.dispose_runtime_profile()
