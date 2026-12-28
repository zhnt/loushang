"""One foreground Coding turn, with no automatic retry or publication."""

import asyncio
from contextlib import AsyncExitStack
from dataclasses import dataclass
from secrets import token_hex

from loushang.appserver.protocol import (
    MuxAttachV1,
    MuxCloseV1,
    MuxCreateV1,
    MuxDetachV1,
    MuxMemberOpenV1,
    MuxSelectorV1,
    SessionIdentityV1,
    SessionOpenSpecV1,
    SessionScopeV1,
    SessionSnapshotRequestV1,
    SessionSnapshotV1,
    SessionSubmissionModeV1,
    TranscriptRecordKindV1,
    TurnInterruptV1,
    TurnTextV1,
)
from loushang.ppt.document import Outline, parse_outline

from .ports import CodingScope, OpenCoding


@dataclass(frozen=True, slots=True)
class Suggestion:
    session_id: str
    outline: Outline


def _idle(snapshot: SessionSnapshotV1, identity: SessionIdentityV1) -> None:
    if (
        snapshot.identity != identity
        or snapshot.running
        or snapshot.user_choice is not None
        or snapshot.submission_mode is not SessionSubmissionModeV1.LEGACY
    ):
        raise ValueError("Incompatible Coding snapshot")


async def _one(scope: CodingScope, prompt: str, cleanup: AsyncExitStack) -> Suggestion:
    client = scope.client
    continuity = token_hex(16)
    spec = SessionOpenSpecV1(
        "coding", continuity, SessionScopeV1.CWD, scope.fingerprint, "PPT outline"
    )
    name = "ppt-" + token_hex(12)
    mux = await client.create_mux(MuxCreateV1(name))
    if mux.members or mux.name != name:
        raise ValueError("Expected a new dedicated mux")
    selector = MuxSelectorV1(mux_space_id=mux.mux_space_id)
    cleanup.push_async_callback(client.close_mux, MuxCloseV1(selector))
    opened = await client.open_member(MuxMemberOpenV1(selector, spec))
    if opened.mux_space_id != mux.mux_space_id or len(opened.members) != 1:
        raise ValueError("Unexpected Coding route")
    member = opened.members[0]
    identity = member.session
    if identity != SessionIdentityV1(
        "coding", continuity, identity.session_id, spec.scope, spec.scope_fingerprint
    ):
        raise ValueError("Unexpected Coding Session")
    attachment = await client.attach_mux(MuxAttachV1(selector))
    key = (attachment.attachment_id, attachment.controller_generation)
    if attachment.mux_space != opened:
        raise ValueError("Unexpected attachment")
    cleanup.push_async_callback(client.detach_mux, MuxDetachV1(*key))
    initial = attachment.sessions[0].snapshot
    _idle(initial, identity)
    if initial.records:
        raise ValueError("Expected an empty Coding Session")
    request = TurnTextV1(*key, member.member_id, prompt)
    if scope.admit(identity, prompt) is not True:
        raise PermissionError("Coding delegation not admitted")
    try:
        await client.start_turn(request)
        snapshot = await client.snapshot_session(
            SessionSnapshotRequestV1(*key, member.member_id)
        )
        _idle(snapshot, identity)
        if len(snapshot.records) != 2:
            raise ValueError("Incomplete or ambiguous Coding turn")
        user, reply = snapshot.records
        if (
            user.kind != TranscriptRecordKindV1.USER
            or user.text != prompt
            or reply.kind != TranscriptRecordKindV1.ASSISTANT
            or len(prompt) + len(reply.text) > 16384
            or scope.confirm(identity, prompt, reply.text) is not True
        ):
            raise ValueError("Unconfirmed Coding response")
        return Suggestion(identity.session_id, parse_outline(reply.text))
    except BaseException:
        cleanup.push_async_callback(
            client.interrupt_turn, TurnInterruptV1(*key, member.member_id)
        )
        raise


async def suggest_outline(brief: str, open_coding: OpenCoding) -> Suggestion:
    """The host confirms the full original stop and messages before mux disposal."""
    if not brief.strip() or len(brief.encode()) > 4096 or "\x00" in brief:
        raise ValueError("Expected a nonempty brief up to 4096 bytes")
    prompt = (
        "Return plain text only. Give a short title, a blank line, then 1-12 "
        "sections separated by blank lines. Each has a short heading and 1-4 "
        "short points on separate lines. No markup. Brief:\n" + brief
    )
    cancellation = None
    try:
        async with open_coding() as scope, AsyncExitStack() as cleanup:
            try:
                async with asyncio.timeout(60):
                    return await _one(scope, prompt, cleanup)
            except asyncio.CancelledError as exc:
                cancellation = exc
                raise
    except Exception as exc:
        if cancellation is not None:
            raise cancellation from exc
        raise
    if cancellation is not None:
        raise cancellation
    raise RuntimeError("Host suppressed a failed turn")
