"""Opt-in local 11I acceptance. No activation on existing client routes."""

from __future__ import annotations

import asyncio
import gc
from dataclasses import replace
from weakref import ref

import pytest

from loushang.appserver.protocol import (
    AppErrorCodeV1 as Code,
)
from loushang.appserver.protocol import (
    AppServiceError,
    InteractionOutcomeV1,
    InteractionRespondV1,
    InvalidAppMessageError,
    MuxAttachV1,
    MuxCreateV1,
    MuxDetachV1,
    MuxMemberOpenV1,
    MuxSelectorV1,
    decode_request,
)
from loushang.appservice.client_scope import ScopedAppServiceV1
from loushang.appservice.observation import MuxObservationV1

from .test_client_scope import _fixture, _question
from .test_managed_mux_close_runtime import member, opened
from .test_runtime import _async_test, _spec


def _stale(view: MuxObservationV1) -> None:
    with pytest.raises(AppServiceError) as error:
        view.read()
    assert error.value.code is Code.STALE_ATTACHMENT


@_async_test
async def test_slow_and_fast_views_never_drain_or_expand_controller_mailbox():
    service, owner, first, second, selector, _, session = await _fixture()
    attachment = await first.attach_mux(MuxAttachV1(selector, mailbox_capacity=8))
    fast = owner.grant_mux_observation(first, attachment)
    slow = owner.grant_mux_observation(first, attachment)
    assert slow.read() == fast.read() == (0,)
    assert {name for name in dir(fast) if not name.startswith("_")} == {"read", "close"}
    assert not hasattr(first, "grant_mux_observation")
    with pytest.raises(AppServiceError) as busy:
        await second.attach_mux(MuxAttachV1(selector))
    assert busy.value.code is Code.ALREADY_ATTACHED

    async def unexpected_snapshot():
        pytest.fail("Observation must not call the Product")

    session.snapshot = unexpected_snapshot
    for cursor in range(1, 65):
        await session.emit(text="private")
        assert fast.read() == (cursor,)
        events = await first.read_events(
            attachment_id=attachment.attachment_id,
            controller_generation=attachment.controller_generation,
        )
        assert [event.event.cursor for event in events] == [cursor]
    assert slow.read() == (64,)
    assert len(service._attachments) == 1
    assert owner.pending_counts == (0, 0)
    await service.close()
    _stale(fast)
    _stale(slow)


@_async_test
async def test_identity_capacity_aliases_and_other_mux_are_independent():
    service, owner, first, second, selector, _, _session = await _fixture()
    attachment = await first.attach_mux(MuxAttachV1(selector))
    foreign_service, _, foreign, *_ = await _fixture()
    for scope, value in ((second, attachment), (first, replace(attachment)), (foreign, attachment)):
        with pytest.raises(AppServiceError) as denied:
            owner.grant_mux_observation(scope, value)
        assert denied.value.code is Code.STALE_ATTACHMENT
    await foreign_service.close()
    views = [owner.grant_mux_observation(first, attachment) for _ in range(8)]
    with pytest.raises(AppServiceError) as full:
        owner.grant_mux_observation(first, attachment)
    assert full.value.code is Code.OPERATION_UNAVAILABLE
    alias = views[0]
    alias.close()
    views[0].close()
    _stale(alias)
    replacement = owner.grant_mux_observation(first, attachment)
    assert replacement.read() == views[1].read() == (0,)
    other = await second.create_mux(MuxCreateV1("other"))
    empty = await second.attach_mux(MuxAttachV1(MuxSelectorV1(mux_space_id=other.mux_space_id)))
    separate = owner.grant_mux_observation(second, empty)
    await first.detach_mux(MuxDetachV1(attachment.attachment_id, attachment.controller_generation))
    for view in [*views, replacement]:
        _stale(view)
    assert separate.read() == ()
    owner.fence()
    _stale(separate)
    await service.close()


@_async_test
async def test_admission_fences_before_refresh_snapshot_and_membership_changes():
    service, owner, first, _, selector, _, session = await _fixture()
    old = await first.attach_mux(MuxAttachV1(selector))
    before = owner.grant_mux_observation(first, old)
    session.snapshot_entered, session.snapshot_release = asyncio.Event(), asyncio.Event()
    refreshing = asyncio.create_task(first.attach_mux(MuxAttachV1(selector)))
    await asyncio.wait_for(session.snapshot_entered.wait(), 2)
    _stale(before)
    session.snapshot_release.set()
    refreshed = await refreshing
    with pytest.raises(AppServiceError) as stale:
        owner.grant_mux_observation(first, old)
    assert stale.value.code is Code.STALE_ATTACHMENT
    current = owner.grant_mux_observation(first, refreshed)
    await first.open_member(MuxMemberOpenV1(selector, _spec("two")))
    _stale(current)
    await session.emit()
    changed = await first.attach_mux(MuxAttachV1(selector))
    assert owner.grant_mux_observation(first, changed).read() == (1, 0)
    _stale(before)
    await service.close()


@_async_test
async def test_one_controller_decides_even_during_concurrent_observation():
    service, owner, first, second, selector, mux, session = await _fixture()
    attachment = await first.attach_mux(MuxAttachV1(selector))
    view = owner.grant_mux_observation(first, attachment)
    await _question(session)
    decision = InteractionRespondV1(
        attachment.attachment_id, attachment.controller_generation,
        mux.members[0].member_id, "question-1", InteractionOutcomeV1.APPROVE,
    )
    entered, release = asyncio.Event(), asyncio.Event()
    original = session.respond_interaction

    async def held(*args):
        entered.set()
        await release.wait()
        return await original(*args)

    session.respond_interaction = held
    response = asyncio.create_task(first.respond_interaction(decision))
    await asyncio.wait_for(entered.wait(), 2)
    assert view.read() == (1,)
    with pytest.raises(AppServiceError) as foreign:
        await second.respond_interaction(decision)
    assert foreign.value.code is Code.STALE_ATTACHMENT
    view.close()
    release.set()
    await response
    await service.close()
    assert [item for item in session.calls if item[0] == "interaction"] == [
        ("interaction", ("question-1", InteractionOutcomeV1.APPROVE))
    ]


@_async_test
async def test_cleanup_failure_and_replacement_never_restore_views():
    service, owner, first, second, selector, _, session = await _fixture()
    old = await first.attach_mux(MuxAttachV1(selector))
    view = owner.grant_mux_observation(first, old)
    await _question(session)
    original = session.respond_interaction

    async def fail(*args):
        raise RuntimeError("denial unavailable")

    session.respond_interaction = fail
    with pytest.raises(AppServiceError) as failure:
        await first.close()
    assert failure.value.code is Code.CLEANUP_INCOMPLETE
    _stale(view)
    session.respond_interaction = original
    await first.close()
    new = await second.attach_mux(MuxAttachV1(selector))
    assert owner.grant_mux_observation(second, new).read() == (1,)
    _stale(view)
    await service.close()


async def _retired_view(managed):
    if managed:
        service, *_, request = await opened()
        await member(service, request)
        owner = ScopedAppServiceV1(service)
        scope = owner.open_client_scope()
        selector = MuxSelectorV1(mux_space_id=request.mux_space_id)
    else:
        service, owner, scope, _, selector, _, session = await _fixture()
    attachment = await scope.attach_mux(MuxAttachV1(selector, mailbox_capacity=8))
    view = owner.grant_mux_observation(scope, attachment)
    assert view.read() == (0,)
    if managed:
        await scope.close_managed_mux(request)
    else:
        for _ in range(9):
            await session.emit()
    _stale(view)
    with pytest.raises(AppServiceError) as stale:
        owner.grant_mux_observation(scope, attachment)
    assert stale.value.code is Code.STALE_ATTACHMENT
    await service.close()
    return ref(owner), view


@pytest.mark.parametrize("managed", [False, True])
def test_lagged_or_removed_attachment_cannot_keep_application_alive(managed):
    owner, view = asyncio.run(_retired_view(managed))
    gc.collect()
    assert owner() is None
    _stale(view)


@_async_test
async def test_managed_admission_blocks_read_and_grant_until_released():
    from loushang.appservice.managed_mux_close import ManagedMuxCloseUseV1

    service, *_, request = await opened()
    owner = ScopedAppServiceV1(service)
    scope = owner.open_client_scope()
    selector = MuxSelectorV1(mux_space_id=request.mux_space_id)
    attachment = await scope.attach_mux(MuxAttachV1(selector))
    view = owner.grant_mux_observation(scope, attachment)
    async with service._managed_close_permission(request, ManagedMuxCloseUseV1.OBSERVE):
        with pytest.raises(AppServiceError) as read:
            view.read()
        with pytest.raises(AppServiceError) as grant:
            owner.grant_mux_observation(scope, attachment)
        assert read.value.code is grant.value.code is Code.OPERATION_UNAVAILABLE
    assert view.read() == ()
    await scope.close()
    await service.close()


@_async_test
async def test_managed_shutdown_after_removal_without_observation():
    service, *_, request = await opened()
    await member(service, request)
    scope = ScopedAppServiceV1(service).open_client_scope()
    await scope.attach_mux(MuxAttachV1(MuxSelectorV1(mux_space_id=request.mux_space_id)))
    await scope.close_managed_mux(request)
    assert not service._attachments
    await service.close()


def test_existing_wire_rejects_observation_instead_of_attaching():
    with pytest.raises(InvalidAppMessageError):
        decode_request(
            b'{"protocolVersion":"loushang.app/v1","requestId":"r",'
            b'"operation":"mux/observe","payload":{}}'
        )
    with pytest.raises(InvalidAppMessageError):
        decode_request(
            b'{"protocolVersion":"loushang.app/v1","requestId":"r","operation":"mux/attach",'
            b'"payload":{"selector":{"muxSpaceId":null,"name":"dev"},'
            b'"mailboxCapacity":64,"role":"observer"}}'
        )
