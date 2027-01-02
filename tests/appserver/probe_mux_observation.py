"""Explicit 11I2 acceptance on private pipes. No listener or live service."""

from __future__ import annotations

import asyncio
import copy
import os
import sys
from pathlib import Path
from typing import cast

import pytest

from loushang.appserver.framing import (
    AppConnectionClosedError,
    AsyncioStreamTransportV1,
    _SizedFramedStream,
)
from loushang.appserver.observation import MuxObservationV1, server, wire
from loushang.appserver.observation.client import ObservationClientV1
from loushang.appserver.observation.server import (
    ObservationApprovalV1,
    ObservationServerV1,
)
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    InteractionOutcomeV1,
    InteractionRespondV1,
    InvalidAppMessageError,
    MuxAttachV1,
)
from loushang.appservice.observation import MuxObservationV1 as LocalView
from tests.appservice.test_client_scope import _fixture, _question
from tests.appservice.test_runtime import _async_test

from .test_connection import _pair


@_async_test
async def test_private_child_sees_activity_while_only_the_controller_decides():
    assert LocalView is MuxObservationV1
    service, owner, first, second, selector, mux, session = await _fixture()
    attached = await first.attach_mux(MuxAttachV1(selector))
    process = await asyncio.create_subprocess_exec(
        sys.executable, str(Path(__file__).with_name("_observation_child.py")),
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE, env={**os.environ, "PYTHONPATH": str(Path("src").resolve())},
    )
    assert process.stdin and process.stdout and process.stderr
    transport = AsyncioStreamTransportV1(process.stdout, process.stdin)
    approval = ObservationApprovalV1(
        transport, lambda: owner.grant_mux_observation(first, attached)
    )
    peer = ObservationServerV1(transport, approval)
    serving = asyncio.create_task(peer.serve())
    try:
        async with asyncio.timeout(15):
            assert (await process.stderr.readline()).strip() == b"initial"
            await _question(session)
            assert (await process.stderr.readline()).strip() == b"changed"
            assert len(service._attachments) == 1
            events = await first.read_events(
                attachment_id=attached.attachment_id,
                controller_generation=attached.controller_generation,
            )
            assert [event.event.cursor for event in events] == [1]
            answer = InteractionRespondV1(
                attached.attachment_id, attached.controller_generation,
                mux.members[0].member_id, "question-1", InteractionOutcomeV1.APPROVE,
            )
            with pytest.raises(AppServiceError) as denied:
                await second.respond_interaction(answer)
            assert denied.value.code is AppErrorCodeV1.STALE_ATTACHMENT
            peer.revoke()
            await first.respond_interaction(answer)
            await serving
            assert await process.wait() == 0
            # A request may have raced revocation. The terminated server never
            # dispatches it, and the child cannot send another without a reply.
            remaining = await process.stdout.read()
            assert not remaining or (
                len(remaining) == 21 and remaining[:5] == (17).to_bytes(4, "big") + b"R"
            )
            assert process.stdin.is_closing() and process.stdout.at_eof()
            assert await process.stderr.read() == b""
            assert [call for call in session.calls if call[0] == "interaction"] == [
                ("interaction", ("question-1", InteractionOutcomeV1.APPROVE))
            ]
    finally:
        await peer.close()
        await serving
        if process.returncode is None:
            process.kill()
            await process.wait()
        await service.close()


class _Writer:
    def __init__(self, reader):
        self.reader = reader
        self.frames = []
        self.closed = False
        self.blocked = asyncio.Event()
        self.entered = asyncio.Event()
        self.release = asyncio.Event()
        self.release.set()

    def write(self, frame):
        assert not self.closed
        self.frames.append(frame[4:])
        self.reader.feed_data(frame)

    async def drain(self):
        if len(self.frames) > 1 and self.blocked.is_set():
            self.entered.set()
            await self.release.wait()

    def close(self):
        if not self.closed:
            self.closed = True
            self.reader.feed_eof()

    async def wait_closed(self):
        pass


class _View:
    def __init__(self):
        self.reads = 0
        self.closed = 0

    def read(self):
        assert not self.closed
        self.reads += 1
        return (self.reads,)

    def close(self):
        self.closed += 1


class _Pair:
    def __init__(self):
        self.client, raw = _pair()
        self.writer = _Writer(self.client.reader)
        self.pipe = AsyncioStreamTransportV1(raw.reader, cast(asyncio.StreamWriter, self.writer))
        self.frames = _SizedFramedStream(self.client, max_payload=wire.MAX_PAYLOAD)
        self.view = _View()
        self.issued = 0
        self.approval = ObservationApprovalV1(self.pipe, self.issue)

    def issue(self):
        self.issued += 1
        return self.view

    def claim(self):
        return ObservationServerV1(self.pipe, self.approval)

    async def hello(self):
        await self.frames.send(wire.HELLO)
        return wire.parse_ready(await asyncio.wait_for(self.frames.receive(), 1))


@_async_test
async def test_approval_is_one_use_for_the_exact_pipe_even_on_refusal():
    wrong, chosen = _Pair(), _Pair()
    for clone in (copy.copy, copy.deepcopy):
        with pytest.raises(TypeError):
            clone(chosen.approval)
    with pytest.raises(AppServiceError) as denied:
        ObservationServerV1(wrong.pipe, chosen.approval)
    assert denied.value.code is AppErrorCodeV1.PERMISSION_DENIED
    with pytest.raises(AppServiceError):
        chosen.claim()
    wrong.approval.revoke()
    with pytest.raises(AppServiceError):
        wrong.claim()
    good = _Pair()
    peer = good.claim()
    with pytest.raises(AppServiceError):
        good.claim()
    assert not good.writer.closed
    peer.revoke()
    await peer.close()
    await peer.serve()
    assert good.writer.closed and not good.issued and not wrong.issued and not chosen.issued


@pytest.mark.parametrize("bad", [b"loushang.mux-observation/v0", b"mux/attach", b"H", b"R"])
def test_old_or_wrong_open_does_not_issue_a_view(bad):
    async def scenario():
        pair = _Pair()
        await pair.frames.send(bad)
        await pair.claim().serve()
        assert pair.writer.closed and not pair.issued and not pair.writer.frames

    asyncio.run(scenario())


@pytest.mark.parametrize("partial", [b"", b"\x00", b"\x00\x00\x00\x10abc", (545).to_bytes(4, "big")])
def test_handshake_covers_idle_partial_and_oversize(partial, monkeypatch):
    async def scenario():
        pair = _Pair()
        await pair.client.write(partial)
        await asyncio.wait_for(pair.claim().serve(), 1)
        assert pair.writer.closed and not pair.issued

    monkeypatch.setattr(wire, "TIMEOUT", 0.05)
    asyncio.run(scenario())


@_async_test
async def test_wrong_receipt_after_first_read_does_not_sample_again():
    pair = _Pair()
    serving = asyncio.create_task(pair.claim().serve())
    receipt = await pair.hello()
    await pair.frames.send(wire.request(receipt))
    await pair.frames.send(wire.request(receipt))
    await asyncio.wait_for(serving, 1)
    assert len(pair.writer.frames) == 2 and pair.view.reads == pair.view.closed == 1


@_async_test
async def test_blocked_drain_revocation_prevents_queued_followup():
    pair = _Pair()
    pair.writer.blocked.set()
    pair.writer.release.clear()
    peer = pair.claim()
    serving = asyncio.create_task(peer.serve())
    receipt = await pair.hello()
    await pair.frames.send(wire.request(receipt))
    await asyncio.wait_for(pair.writer.entered.wait(), 1)
    next_receipt, values = wire.parse_data(await pair.frames.receive(), None)
    assert values == (1,)
    await pair.frames.send(wire.request(next_receipt))
    peer.revoke()
    assert pair.view.closed == 1
    await asyncio.wait_for(serving, 1)
    assert pair.writer.closed and pair.view.reads == 1 and len(pair.writer.frames) == 2


@pytest.mark.parametrize("host_revoke", [False, True])
def test_revoke_during_throttle_never_sends_previous_values(host_revoke, monkeypatch):
    async def scenario():
        service, owner, first, _, selector, _, session = await _fixture()
        attached = await first.attach_mux(MuxAttachV1(selector))
        pair = _Pair()
        pair.approval = ObservationApprovalV1(
            pair.pipe, lambda: owner.grant_mux_observation(first, attached)
        )
        peer = pair.claim()
        serving = asyncio.create_task(peer.serve())
        client = ObservationClientV1(pair.client)
        assert await client.read() == (0,)
        await session.emit()
        waiting = asyncio.create_task(client.read())
        await asyncio.wait_for(entered.wait(), 1)
        if host_revoke:
            peer.revoke()
        else:
            await first.attach_mux(MuxAttachV1(selector))
        resume.set()
        with pytest.raises(AppConnectionClosedError):
            await waiting
        await serving
        assert len(pair.writer.frames) == 2
        await service.close()

    entered, resume = asyncio.Event(), asyncio.Event()
    original = server.sleep

    async def pause(delay):
        if delay > 0:
            entered.set()
            await resume.wait()
        else:
            await original(delay)

    monkeypatch.setattr(server, "sleep", pause)
    asyncio.run(asyncio.wait_for(scenario(), 3))


@pytest.mark.parametrize("values", [(True,), (-1,), (2**64,), (0,) * 65, ("private",)])
def test_cursor_values_must_fit_without_conversion(values):
    with pytest.raises(InvalidAppMessageError):
        wire.data(b"a" * 16, values, None)


def test_wire_checks_both_sides_and_fixed_membership():
    receipt = b"a" * 16
    for values in ((), (2**64 - 1,), tuple(range(64))):
        assert wire.parse_data(wire.data(receipt, values, None), None) == (receipt, values)
    for bad in (b"", b"D" + receipt + b"x", b"D" + receipt + bytes(65 * 8), wire.ready(receipt)):
        with pytest.raises(InvalidAppMessageError):
            wire.parse_data(bad, None)
    for previous in ((3,), (1, 2)):
        with pytest.raises(InvalidAppMessageError):
            wire.parse_data(wire.data(receipt, (2,), None), previous)


@_async_test
async def test_close_waiter_cancellation_and_retryable_cleanup():
    pair = _Pair()
    peer = pair.claim()
    serving = asyncio.create_task(peer.serve())
    await pair.hello()
    entered, release = asyncio.Event(), asyncio.Event()

    async def failed_close():
        entered.set()
        await release.wait()
        raise RuntimeError("private native fault")

    original = pair.writer.wait_closed
    pair.writer.wait_closed = failed_close
    stopping = asyncio.create_task(peer.close())
    await asyncio.wait_for(entered.wait(), 1)
    stopping.cancel()
    with pytest.raises(asyncio.CancelledError):
        await stopping
    release.set()
    with pytest.raises(AppServiceError) as debt:
        await serving
    assert debt.value.code is AppErrorCodeV1.CLEANUP_INCOMPLETE
    pair.writer.wait_closed = original
    await peer.close()
    await peer.close()
    assert pair.view.closed == 1 and pair.writer.closed


@_async_test
async def test_client_rejects_concurrent_read_and_drops_late_delivery():
    raw, remote = _pair()
    client = ObservationClientV1(raw)
    frames = _SizedFramedStream(remote, max_payload=wire.MAX_PAYLOAD)
    waiting = asyncio.create_task(client.read())
    assert await frames.receive() == wire.HELLO
    with pytest.raises(AppServiceError) as busy:
        await client.read()
    assert busy.value.code is AppErrorCodeV1.OPERATION_UNAVAILABLE
    await frames.send(wire.ready(b"a" * 16))
    assert await frames.receive() == wire.request(b"a" * 16)
    await frames.send(wire.data(b"b" * 16, (5,), None))
    await client.close()
    with pytest.raises(AppConnectionClosedError):
        await waiting
    with pytest.raises(AppConnectionClosedError):
        await client.read()


@_async_test
async def test_cancelled_client_cannot_resume_after_an_uncertain_read():
    raw, remote = _pair()
    client = ObservationClientV1(raw)
    frames = _SizedFramedStream(remote, max_payload=wire.MAX_PAYLOAD)
    waiting = asyncio.create_task(client.read())
    assert await frames.receive() == wire.HELLO
    waiting.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiting
    assert raw.closed
    with pytest.raises(AppConnectionClosedError):
        await client.read()


def test_idle_after_grant_releases_view_and_transport(monkeypatch):
    async def scenario():
        pair = _Pair()
        serving = asyncio.create_task(pair.claim().serve())
        await pair.hello()
        await asyncio.wait_for(serving, 1)
        assert pair.view.closed == 1 and pair.writer.closed and not pair.view.reads

    monkeypatch.setattr(server, "_IDLE", 0.05)
    asyncio.run(scenario())


@_async_test
async def test_eight_existing_grants_refuse_private_peer_without_an_extra_scope():
    service, owner, first, _, selector, _, _session = await _fixture()
    attached = await first.attach_mux(MuxAttachV1(selector))
    views = [owner.grant_mux_observation(first, attached) for _ in range(8)]
    pair = _Pair()
    pair.approval = ObservationApprovalV1(
        pair.pipe, lambda: owner.grant_mux_observation(first, attached)
    )
    serving = asyncio.create_task(pair.claim().serve())
    with pytest.raises(AppConnectionClosedError):
        await ObservationClientV1(pair.client).read()
    await serving
    assert len(owner._scopes) == 2
    assert not pair.writer.frames and all(view.read() == (0,) for view in views)
    await service.close()


def test_stalled_close_is_bounded_and_keeps_one_owner(monkeypatch):
    async def scenario():
        pair = _Pair()
        peer = pair.claim()
        release = asyncio.Event()
        attempts = 0

        async def delayed():
            nonlocal attempts
            attempts += 1
            while not release.is_set():
                try:
                    await release.wait()
                except asyncio.CancelledError:
                    continue

        pair.writer.wait_closed = delayed
        try:
            for _ in range(2):
                with pytest.raises(AppServiceError) as debt:
                    await asyncio.wait_for(peer.close(), 1)
                assert debt.value.code is AppErrorCodeV1.CLEANUP_INCOMPLETE
            assert attempts == 1
        finally:
            release.set()
            await peer.close()
        assert attempts == 1

    monkeypatch.setattr(wire, "TIMEOUT", 0.05)
    asyncio.run(scenario())


@_async_test
async def test_slow_and_fast_channels_are_independent_on_same_attachment():
    service, owner, first, _, selector, _, session = await _fixture()
    attachment = await first.attach_mux(MuxAttachV1(selector))

    def issue():
        return owner.grant_mux_observation(first, attachment)

    slow, fast = _Pair(), _Pair()
    slow.writer.blocked.set()
    slow.writer.release.clear()
    left = ObservationServerV1(slow.pipe, ObservationApprovalV1(slow.pipe, issue))
    right = ObservationServerV1(fast.pipe, ObservationApprovalV1(fast.pipe, issue))
    servers = [asyncio.create_task(peer.serve()) for peer in (left, right)]
    try:
        async with asyncio.timeout(3):
            client = ObservationClientV1(fast.client)
            await slow.frames.send(wire.request(await slow.hello()))
            await slow.writer.entered.wait()
            assert await client.read() == (0,)
            await session.emit()
            assert await client.read() == (1,)
            assert len(service._attachments) == 1
            left.revoke()
            await session.emit()
            assert await client.read() == (2,)
            await client.close()
            await asyncio.gather(*servers)
    finally:
        await asyncio.gather(left.close(), right.close())
        await service.close()
