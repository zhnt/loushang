"""Explicit local checks for the optional scoped V1 batch path."""

import asyncio

import pytest

from loushang.appserver.dispatch import _can_batch, dispatch_request
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppOperationV1,
    AppRequestV1,
    AppResponseV1,
    AppServiceError,
    AttachmentEventsV1,
    AttachmentEventV1,
    AttachmentReadEventsV1,
    InvalidAppMessageError,
    MuxAttachV1,
    SessionEventKindV1,
    SessionEventV1,
)
from loushang.appserver.protocol.codec import (
    MAX_MESSAGE_BYTES,
    decode_response,
    encode_response,
)
from loushang.appservice.runtime import _Attachment

from .test_client_scope import _fixture


def _delta(n, text, member="m"):
    return AttachmentEventV1(
        "a" * 512, member, SessionEventV1(member, n, SessionEventKindV1.ASSISTANT_DELTA, text)
    )


def test_maximum_escape_frame():
    item = _delta(2**63 - 1, "\0" * 1024, "s" * 512)
    assert _can_batch(item)
    response = AppResponseV1("r" * 512, AttachmentEventsV1((item,) * 64))
    wire = encode_response(response)
    assert len(wire) <= 559104 < MAX_MESSAGE_BYTES
    assert decode_response(wire) == response
    assert not _can_batch(_delta(2**63, "x"))


@pytest.mark.parametrize("boundary", ["\ud800", "x" * 1025, None])
def test_boundary_never_consumes_adjacent_members(boundary):
    mailbox = _Attachment(
        attachment_id="a" * 512, mux_space_id="mux", controller_generation=1, mailbox_capacity=4,
    )
    items = (_delta(1, "一"), _delta(1, "二", "b"), _delta(2, boundary), _delta(2, "三", "b"))
    for item in items:
        mailbox._put(item)
    assert mailbox.read(limit=64, can_batch=_can_batch) == items[:2]
    single = mailbox.read(limit=64, can_batch=_can_batch)
    assert single == items[2:3]
    if boundary == "\ud800":
        with pytest.raises(InvalidAppMessageError):
            encode_response(AppResponseV1("r", AttachmentEventsV1(single)))
    assert mailbox.read(limit=64, can_batch=_can_batch) == items[3:]
    assert not mailbox.queue


def test_scoped_frame_checks_authority_after_waiting_and_honors_single_read():
    async def run():
        service, _, first, second, selector, mux, session = await _fixture()
        try:
            view = await first.attach_mux(MuxAttachV1(selector))
            aid, gen = view.attachment_id, view.controller_generation
            mailbox = service._attachments[aid][1]
            for cursor in range(1, 5):
                mailbox.push(SessionEventV1(
                    session.identity.session_id, cursor, SessionEventKindV1.ASSISTANT_DELTA, "x"
                ))

            async def poll(scope, limit):
                result = await dispatch_request(scope, AppRequestV1(
                    "r", AppOperationV1.ATTACHMENT_READ_EVENTS, AttachmentReadEventsV1(aid, gen, limit)
                ))
                return [item.event.cursor for item in result.events]

            with pytest.raises(AppServiceError) as error:
                await poll(second, 64)
            assert error.value.code is AppErrorCodeV1.STALE_ATTACHMENT
            assert await poll(first, 1) == [1]
            assert await poll(first, 2) == [2, 3]
            async with service._state_lock:
                pending = asyncio.create_task(poll(first, 64))
                await asyncio.sleep(0)
                assert not pending.done()
                first._attachment(aid, gen).fence()
            with pytest.raises(AppServiceError) as stale:
                await pending
            assert stale.value.code is AppErrorCodeV1.STALE_ATTACHMENT
            assert [item.event.cursor for item in mailbox.queue] == [4]
        finally:
            await service.close()

    asyncio.run(run())
