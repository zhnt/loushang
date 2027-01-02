"""Opt-in Linux service admission, exercised outside the default check routes."""
from __future__ import annotations

import asyncio
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from secrets import token_bytes

import pytest

from loushang.appserver.framing import AppConnectionClosedError
from loushang.appserver.local import (
    LocalAppClientConnectionV1,
    LocalAppServerV1,
    LocalConnectionModeV1,
    open_activity_stream,
)
from loushang.appserver.local_record import (
    LocalConnectionDirectoryV1,
    LocalRecordScopeV1,
)
from loushang.appserver.observation.service_client import Manager, Receiver
from loushang.appserver.protocol import (
    AppServiceError,
    MuxAttachV1,
    SessionScopeV1,
)
from tests.appservice.test_client_scope import _fixture, _question

pytestmark = pytest.mark.skipif(sys.platform != 'linux', reason='local Linux activity')


@asynccontextmanager
async def _live(tmp_path):
    service, owner, first, second, selector, mux, session = await _fixture()
    await second.close()
    directory = LocalConnectionDirectoryV1(tmp_path / "service")
    stop = asyncio.Event()
    server = LocalAppServerV1(
        directory, "local", application_id="service", product_id="coding",
        scopes=(LocalRecordScopeV1(SessionScopeV1.CWD, "a" * 64),),
        scope_factory=owner.open_client_scope, request_stop=lambda _: stop.set(),
        sharing=owner.bind_sharing,
    )
    client = LocalAppClientConnectionV1(directory, "local", activity=True)
    try:
        await server.start()
        await client.start()
        attached = await client.client.attach_mux(MuxAttachV1(selector))
        yield client, attached, server, directory, stop, session, owner, first, selector
    finally:
        await client.close()
        await server.close()
        await service.close()
        directory.close()


async def _offer(client, attached, pid):
    control = client.activity
    manager = Manager(await open_activity_stream(control.endpoint))
    sender, recipient = token_bytes(16), token_bytes(16)
    ticket = await manager.propose(
        control, attached.attachment_id, attached.controller_generation,
        pid, sender, recipient,
    )
    return manager, ticket, sender, recipient


async def _pair(client, attached):
    manager, ticket, sender, recipient = await _offer(client, attached, os.getpid())
    observer = Receiver(await open_activity_stream(ticket.endpoint))
    challenge = await observer.claim(ticket, recipient)
    await manager.approve(challenge)
    await observer.ready()
    return manager, observer, sender, recipient, ticket


def test_independent_readers_replay_renew_and_revoke(tmp_path):
    async def scenario():
        async with _live(tmp_path) as (client, attached, server, _, _, session, owner, first, selector):
            assert not hasattr(first, "bind_sharing")
            with pytest.raises(AppServiceError):
                owner.bind_sharing(first).propose(
                    attached.attachment_id, attached.controller_generation, os.getpid(),
                    token_bytes(16), token_bytes(16), token_bytes(16), lambda: None,
                )
            a, b = await _pair(client, attached), await _pair(client, attached)
            assert server.connection_counts == (0, 1)
            try:
                for manager, observer, sender, recipient, ticket in (a, b):
                    await observer.renew(recipient)
                    await manager.renew(sender)
                    with pytest.raises(AppConnectionClosedError):
                        duplicate = Receiver(await open_activity_stream(ticket.endpoint))
                        await duplicate.claim(ticket, recipient)
                    assert await observer.read() == (0,)
                await a[0].stop()
                with pytest.raises(AppConnectionClosedError):
                    await a[1].read()
                await _question(session)
                assert await b[1].read() == (1,)
                assert await client.client.list_muxes()
                await client.client.attach_mux(MuxAttachV1(selector))
                with pytest.raises(AppConnectionClosedError):
                    await b[1].read()
            finally:
                await asyncio.gather(*(port.close() for pair in (a, b) for port in pair[:2]))
    asyncio.run(scenario())


def test_distinct_process_without_control_record(tmp_path):
    async def scenario():
        async with _live(tmp_path) as (client, attached, server, *_):
            child = await asyncio.create_subprocess_exec(
                sys.executable, str(Path(__file__).with_name('_service_receiver.py')),
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                env={"PYTHONPATH": str(Path('src').resolve())}, cwd=tmp_path,
            )
            assert child.stdin and child.stdout
            manager, ticket, _, recipient = await _offer(client, attached, child.pid)
            try:
                async with asyncio.timeout(20):
                    wrong = Receiver(await open_activity_stream(ticket.endpoint))
                    with pytest.raises(AppConnectionClosedError):
                        await wrong.claim(ticket, recipient)
                    child.stdin.write(ticket.encode() + recipient)
                    await manager.approve(await child.stdout.readexactly(16))
                    assert await child.stdout.readexactly(1) == b"R"
                    assert server.connection_counts == (0, 1)
                    assert await child.wait() == 0
                    with pytest.raises(AppConnectionClosedError):
                        await manager.stop()
            finally:
                await manager.close()
                if child.returncode is None:
                    child.kill()
                    await child.wait()
    asyncio.run(scenario())


def test_existing_stop_slot_at_capacity(tmp_path):
    async def scenario():
        async with _live(tmp_path) as (client, attached, server, directory, stop, *rest):
            pairs, clients = [], []
            try:
                for _ in range(8):
                    pairs.append(await _pair(client, attached))
                with pytest.raises(AppServiceError):
                    await _offer(client, attached, os.getpid())
                for _ in range(6):
                    connection = LocalAppClientConnectionV1(directory, "local")
                    clients.append(connection)
                    await connection.start()
                assert server.connection_counts == (0, 7)
                extra = LocalAppClientConnectionV1(directory, "local", activity=True)
                clients.append(extra)
                with pytest.raises(AppServiceError):
                    await extra.start()
                stopping = LocalAppClientConnectionV1(
                    directory, "local", mode=LocalConnectionModeV1.STOP,
                )
                clients.append(stopping)
                await stopping.start()
                assert stop.is_set()
            finally:
                await asyncio.gather(*(port.close() for pair in pairs for port in pair[:2]))
                await asyncio.gather(*(c.close() for c in clients))
    asyncio.run(scenario())


def test_wrong_pid_role_or_version_and_abandoned_confirmation(tmp_path):
    from loushang.appserver.observation.service_wire import frames

    async def scenario():
        async with _live(tmp_path) as (client, attached, server, directory, _, _, owner, _, _):
            endpoint = client.activity.endpoint
            controller = next(iter(owner._controllers.values()))
            for payload in (b"M2", b"stop", b"R" + bytes(16), b"app", b"O1" + bytes(48)):
                stream = frames(await open_activity_stream(endpoint))
                try:
                    await stream.send(payload)
                    with pytest.raises(AppConnectionClosedError):
                        await stream.receive()
                finally:
                    await stream.close()
            assert not controller.shares
            manager, ticket, _, reg = await _offer(client, attached, os.getpid())
            observer = Receiver(await open_activity_stream(endpoint))
            await observer.claim(ticket, reg)
            await observer.close()
            async with asyncio.timeout(2):
                while controller.shares:
                    await asyncio.sleep(0)
            await manager.close()
            assert not controller.observations
            assert await client.client.list_muxes()
            assert server.connection_counts == (0, 1)

    asyncio.run(scenario())


def test_lease_deadlines_are_independent_of_reads_and_registration(tmp_path, monkeypatch):
    from loushang.appservice.observation import _lease

    async def scenario():
        async with _live(tmp_path) as (client, attached, server, _, _, _, owner, first, _):
            controller = next(iter(owner._controllers.values()))
            with pytest.raises(AppServiceError):
                owner.bind_sharing(object())
            await first.close()
            with pytest.raises(AppServiceError):
                owner.bind_sharing(first)
            monkeypatch.setattr(_lease, "_LEASE", 0.45)
            manager, observer, sender, _, _ = await _pair(client, attached)
            try:
                assert await observer.read() == (0,)
                await manager.renew(sender)
                assert await observer.read() == (0,)
                async with asyncio.timeout(2):
                    while controller.shares:
                        await asyncio.sleep(0.02)
                with pytest.raises(AppConnectionClosedError):
                    await observer.read()
            finally:
                await asyncio.gather(manager.close(), observer.close())
            monkeypatch.setattr(_lease, "_PENDING", 0.1)
            manager, ticket, _, _ = await _offer(client, attached, os.getpid())
            async with asyncio.timeout(2):
                while controller.shares:
                    await asyncio.sleep(0.02)
            with pytest.raises(AppConnectionClosedError):
                await manager.approve(token_bytes(16))
            assert server.connection_counts == (0, 1)
            assert await client.client.list_muxes()

    asyncio.run(scenario())


def test_control_latency_and_membership_cost(tmp_path, monkeypatch):
    import statistics
    import time
    import tracemalloc

    async def sample(client):
        samples = []
        for _ in range(40):
            before = time.perf_counter()
            assert await client.client.list_muxes()
            samples.append((time.perf_counter() - before) * 1000)
        return round(statistics.median(samples), 3), round(sorted(samples)[37], 3)

    async def scenario():
        async with _live(tmp_path) as (client, attached, server, directory, _, _, owner, first, _):
            timings = {}
            for enabled in [False, True]:
                costs = []
                for _ in range(5):
                    candidate = LocalAppClientConnectionV1(directory, "local", activity=enabled)
                    before = time.perf_counter()
                    await candidate.start()
                    costs.append((time.perf_counter() - before) * 1000)
                    await candidate.close()
                timings[enabled] = round(statistics.median(costs), 3)
            pairs = []
            checked = 0
            check = owner._activity

            def count(*args, **kwargs):
                nonlocal checked
                checked += int(kwargs.get("project", True))
                return check(*args, **kwargs)

            monkeypatch.setattr(owner, "_activity", count)
            tracemalloc.start()
            try:
                idle = await sample(client)
                assert checked == 0
                baseline = tracemalloc.get_traced_memory()[0]
                for _ in range(8):
                    pairs.append(await _pair(client, attached))
                assert checked == 0
                current = checked
                allocated = tracemalloc.get_traced_memory()[0] - baseline
                loaded, *values = await asyncio.gather(
                    sample(client), *(pair[1].read() for pair in pairs)
                )
                assert values == [(0,)] * 8
                assert checked - current == 8
                assert len(owner._controllers) == len(owner._service._attachments) == 1
                assert len(owner._scopes) == 2
                print("local start medians ms", timings, "idle & eight median/p95 ms",
                      idle, loaded, "eight pairs Python allocation delta", allocated)
            finally:
                tracemalloc.stop()
                await asyncio.gather(*(port.close() for pair in pairs for port in pair[:2]))

    asyncio.run(scenario())


@pytest.mark.parametrize('phase', ['grant-manager', 'grant-reader', 'stop-manager', 'stop-reader'])
def test_delivery_failure_revokes_even_without_acknowledgement(tmp_path, monkeypatch, phase):
    from loushang.appserver.framing import _SizedFramedStream

    async def scenario():
        async with _live(tmp_path) as (client, attached, _, _, _, _, owner, *_):
            controller = next(iter(owner._controllers.values()))
            manager, ticket, _, recipient = await _offer(client, attached, os.getpid())
            reader = Receiver(await open_activity_stream(ticket.endpoint))
            challenge = await reader.claim(ticket, recipient)
            original = _SizedFramedStream.send
            failed = asyncio.Event()

            async def drop(stream, data):
                if data[:1] == (b'H' if phase == 'grant-reader' else b'K'):
                    failed.set()
                    raise OSError("simulated lost acknowledgement")
                await original(stream, data)

            try:
                if phase.startswith("stop"):
                    await manager.approve(challenge)
                    await reader.ready()
                monkeypatch.setattr(_SizedFramedStream, 'send', drop)
                if phase == "grant-reader":
                    await manager.approve(challenge)
                    with pytest.raises(AppConnectionClosedError):
                        await reader.ready()
                elif phase == 'grant-manager':
                    with pytest.raises(AppConnectionClosedError):
                        await manager.approve(challenge)
                else:
                    with pytest.raises(AppConnectionClosedError):
                        await (manager if phase == 'stop-manager' else reader).stop()
                assert failed.is_set()
                assert not controller.shares
                assert not controller.observations.views
                assert await client.client.list_muxes()
            finally:
                await asyncio.gather(manager.close(), reader.close())
    asyncio.run(scenario())


def test_read_pacing_does_not_cross_revocation(tmp_path):
    async def scenario():
        async with _live(tmp_path) as (client, attached, *_):
            manager, observer, *_ = await _pair(client, attached)
            request = None
            try:
                assert await observer.read() == (0,)
                request = asyncio.create_task(observer.read())
                await asyncio.sleep(0.04)
                assert not request.done()
                await manager.stop()
                with pytest.raises(AppConnectionClosedError):
                    await request
                assert await client.client.list_muxes()
            finally:
                await asyncio.gather(manager.close(), observer.close())
                if request is not None:
                    await asyncio.gather(request, return_exceptions=True)
    asyncio.run(scenario())


def test_bad_manager_pid_never_mints_an_intent(tmp_path):
    from loushang.appserver.observation import entrance

    async def scenario():
        async with _live(tmp_path) as (client, attached, server, _, _, _, owner, *_):
            listener = next(iter(server._peers))._sharing
            assert isinstance(listener, entrance.Entrance)
            listener._identity = lambda writer: os.getpid() + 1
            with pytest.raises(AppConnectionClosedError):
                await _offer(client, attached, os.getpid())
            assert not next(iter(owner._controllers.values())).shares
            assert await client.client.list_muxes()
    asyncio.run(scenario())


def test_original_grants_and_new_streams_share_one_limit(tmp_path):
    async def scenario():
        async with _live(tmp_path) as (client, attached, server, _, _, _, owner, *_):
            controller = next(iter(owner._controllers.values()))
            borrowed = [owner.grant_mux_observation(controller.scope, controller.attachment)
                        for _ in range(8)]
            manager, ticket, _, registration = await _offer(client, attached, os.getpid())
            receiver = Receiver(await open_activity_stream(ticket.endpoint))
            try:
                with pytest.raises(AppConnectionClosedError):
                    await manager.approve(await receiver.claim(ticket, registration))
                assert all(view.read() == (0,) for view in borrowed)
                assert not controller.shares
                assert server.connection_counts == (0, 1)
            finally:
                for view in borrowed:
                    view.close()
                await asyncio.gather(manager.close(), receiver.close())
    asyncio.run(scenario())


def test_retained_cleanup_at_service_close(tmp_path, monkeypatch):
    from loushang.appserver.observation.entrance import Entrance

    async def scenario():
        async with _live(tmp_path) as (client, attached, server, _, _, _, owner, *_):
            manager, observer, *_ = await _pair(client, attached)
            entrance = next(iter(server._peers))._sharing
            original = Entrance._settle
            failed = asyncio.Event()

            async def fail_once(writer):
                if not failed.is_set():
                    failed.set()
                    raise OSError("transient close failure")
                await original(writer)

            monkeypatch.setattr(Entrance, "_settle", staticmethod(fail_once))
            await manager.stop()
            await observer.close()
            async with asyncio.timeout(3):
                await failed.wait()
                while any(not task.done() for task in entrance._streams.values()):
                    await asyncio.sleep(0)
            assert entrance._streams
            assert not next(iter(owner._controllers.values())).shares
            await server.close()
            assert not entrance._streams
    asyncio.run(scenario())
