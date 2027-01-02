"""Explicit fault injection for ARD-048. No network or model."""

import asyncio

import pytest

from loushang.appserver.protocol import (
    AppServiceError,
    InteractionOutcomeV1,
    InteractionRespondV1,
    MuxAttachV1,
    MuxCreateV1,
    MuxSelectorV1,
    SessionSnapshotRequestV1,
    TurnTextV1,
)

from .test_client_scope import _fixture, _question


def _pair(owner, first, second, old, alive=lambda: True):
    port = owner.bind_sharing(first).handoff
    intent = port.offer(old.attachment_id, old.controller_generation, 10, lambda: True)
    peer = owner.bind_sharing(second).handoff.join(intent.locator, 11, alive)
    peer.confirm(giving=False)
    intent.confirm(giving=True)
    return intent


def test_single_winner_and_old_authority():
    async def run():
        service, owner, first, second, selector, mux, session = await _fixture()
        try:
            old = await first.attach_mux(MuxAttachV1(selector))
            observed = owner.grant_mux_observation(first, old)
            another = await first.create_mux(MuxCreateV1("another"))
            other = await first.attach_mux(MuxAttachV1(MuxSelectorV1(name=another.name)))
            await _question(session)
            intent = _pair(owner, first, second, old)
            third = owner.open_client_scope()
            with pytest.raises(AppServiceError):
                owner.bind_sharing(third).handoff.join(intent.locator, 12, lambda: True)
            assert observed.read()
            new = await second.attach_mux(MuxAttachV1(MuxSelectorV1(name=mux.name)))
            await intent.published()
            assert new.controller_generation > old.controller_generation
            assert not owner._offers.pending
            with pytest.raises(AppServiceError):
                observed.read()
            with pytest.raises(AppServiceError):
                await first.snapshot_session(SessionSnapshotRequestV1(
                    old.attachment_id, old.controller_generation, mux.members[0].member_id,
                ))
            with pytest.raises(AppServiceError):
                await second.respond_interaction(InteractionRespondV1(
                    new.attachment_id, new.controller_generation, mux.members[0].member_id,
                    "question-1", InteractionOutcomeV1.APPROVE,
                ))
            assert session.calls.count(("interaction", ("question-1", InteractionOutcomeV1.DENY))) == 1
            assert first._attachment(other.attachment_id, other.controller_generation)
            await second.close()
            with pytest.raises(AppServiceError):
                await first.attach_mux(MuxAttachV1(selector))
            fresh = owner.open_client_scope()
            await fresh.attach_mux(MuxAttachV1(selector))
            await first.close()
            assert owner._controllers[mux.mux_space_id].scope is fresh
        finally:
            await service.close()
    asyncio.run(run())


@pytest.mark.parametrize("fault", ["eof", "overflow", "late", "snapshot", "wrong", "unapproved"])
def test_publication_faults(fault, monkeypatch):
    async def run():
        service, owner, first, second, selector, mux, session = await _fixture()
        live = True
        original = service.attach_mux
        try:
            old = await first.attach_mux(MuxAttachV1(selector))
            if fault == "unapproved":
                intent = owner.bind_sharing(first).handoff.offer(
                    old.attachment_id, old.controller_generation, 10, lambda: True,
                )
                owner.bind_sharing(second).handoff.join(intent.locator, 11, lambda: True)
            else:
                intent = _pair(owner, first, second, old, lambda: live)

            async def intercept(self, request):
                nonlocal live
                if fault == "snapshot":
                    raise RuntimeError()
                value = await original(request)
                if fault == "late":
                    try:
                        await asyncio.sleep(1)
                    except asyncio.CancelledError:
                        await asyncio.sleep(0.01)
                if fault == "eof":
                    live = False
                if fault == "overflow":
                    service._attachments[value.attachment_id][1].lagged = True
                return value

            monkeypatch.setattr(type(service), "attach_mux", intercept)
            with pytest.raises((RuntimeError, AppServiceError)):
                await second.attach_mux(MuxAttachV1(
                    MuxSelectorV1(name="absent") if fault == "wrong" else selector,
                ))
            with pytest.raises(AppServiceError):
                await intent.published()
            with pytest.raises(AppServiceError):
                await second.attach_mux(MuxAttachV1(selector))
            await first.close()
            assert not owner._controllers and not owner._offers.pending
        finally:
            await service.close()
    asyncio.run(asyncio.wait_for(run(), 2))


@pytest.mark.parametrize("approve", [True, False])
def test_unknown_approval_and_denial_retry(approve):
    async def run():
        service, owner, first, second, selector, mux, session = await _fixture()
        entered, release = asyncio.Event(), asyncio.Event()
        calls = []
        original = session.respond_interaction

        async def fail(key, decision):
            calls.append(decision)
            entered.set()
            await release.wait()
            raise RuntimeError()

        try:
            old = await first.attach_mux(MuxAttachV1(selector))
            await _question(session)
            session.respond_interaction = fail
            if approve:
                pending = asyncio.create_task(first.respond_interaction(InteractionRespondV1(
                    old.attachment_id, old.controller_generation, mux.members[0].member_id,
                    "question-1", InteractionOutcomeV1.APPROVE,
                )))
                await entered.wait()
            else:
                release.set()
            _pair(owner, first, second, old)
            with pytest.raises((AppServiceError, RuntimeError)):
                await second.attach_mux(MuxAttachV1(selector))
            if approve:
                release.set()
                with pytest.raises((AppServiceError, RuntimeError)):
                    await pending
                third = owner.open_client_scope()
                _pair(owner, first, third, old)
                with pytest.raises(AppServiceError):
                    await third.attach_mux(MuxAttachV1(selector))
                assert calls == [InteractionOutcomeV1.APPROVE]
                assert first._attachment(old.attachment_id, old.controller_generation)
            else:
                assert calls == [InteractionOutcomeV1.DENY]
                assert owner._controllers[mux.mux_space_id].fenced
            session.respond_interaction = original
            await first.close()
        finally:
            release.set()
            await service.close()
    asyncio.run(asyncio.wait_for(run(), 2))


def test_accepted_work_has_one_owner_across_old_close():
    async def run():
        service, owner, first, second, selector, mux, session = await _fixture()
        session.turn_entered, session.turn_release = asyncio.Event(), asyncio.Event()
        owner._timeout = 2
        try:
            old = await first.attach_mux(MuxAttachV1(selector))
            request = TurnTextV1(old.attachment_id, old.controller_generation,
                                 mux.members[0].member_id, "retain-once")
            pending = asyncio.create_task(first.start_turn(request))
            await session.turn_entered.wait()
            intent = _pair(owner, first, second, old)
            switch = asyncio.create_task(second.attach_mux(MuxAttachV1(selector)))
            while not intent.moving:
                await asyncio.sleep(0)
            closing = asyncio.create_task(first.close())
            third = owner.open_client_scope()
            with pytest.raises(AppServiceError):
                await third.attach_mux(MuxAttachV1(selector))
            with pytest.raises(AppServiceError):
                await first.start_turn(request)
            assert not switch.done()
            session.turn_release.set()
            new = await switch
            await asyncio.gather(closing, pending, intent.published())
            assert second._attachment(new.attachment_id, new.controller_generation)
            assert session.calls.count(("start", "retain-once")) == 1
            assert ("interrupt", "") not in session.calls
            assert owner.pending_counts == (0, 0)
        finally:
            session.turn_release.set()
            await service.close()
    asyncio.run(asyncio.wait_for(run(), 4))


def test_capacity_revocation_and_no_fallback():
    async def run():
        service, owner, first, second, selector, mux, session = await _fixture()
        try:
            port = owner.bind_sharing(first).handoff
            offers = []
            for i in range(9):
                if i:
                    await first.create_mux(MuxCreateV1(f"other-{i}"))
                old = await first.attach_mux(MuxAttachV1(
                    MuxSelectorV1(name=f"other-{i}") if i else selector,
                ))
                if i == 8:
                    with pytest.raises(AppServiceError):
                        port.offer(old.attachment_id, old.controller_generation, 10, lambda: True)
                    continue
                offers.append(port.offer(old.attachment_id, old.controller_generation, 10, lambda: True))
            assert len(owner._offers.pending) == 8
            receiver = owner.bind_sharing(second).handoff
            claim = receiver.join(offers[0].locator, 21, lambda: True)
            with pytest.raises(AppServiceError):
                claim.confirm(giving=True)
            await first.attach_mux(MuxAttachV1(selector))
            with pytest.raises(AppServiceError):
                claim.confirm(giving=False)
            await first.close()
            assert not owner._offers.pending
            with pytest.raises(AppServiceError):
                await second.attach_mux(MuxAttachV1(selector))
        finally:
            await service.close()
    asyncio.run(run())
