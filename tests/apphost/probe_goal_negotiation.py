"""Opt-in managed negotiation checks, no service child or network."""

import asyncio
import sys
from time import monotonic

import pytest

from loushang.appserver.framing import AppConnectionEOFError
from loushang.appserver.protocol import InvalidAppMessageError
from loushang.appserver.protocol.connection_profile import (
    AppConnectionProfileV1,
    connection_hello,
)
from loushang.appserver.remote_client import RemoteAppClientV1

from .test_managed_connection import committed, fake_connection
from .test_managed_coordinator import coordinator
from .test_managed_coordinator import observed_service_group as observed_service_group
from .test_managed_starter import owners as owners

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux managed journal")


@pytest.mark.parametrize("outcome", ["legacy", "twice", "wrong", "timeout"])
def test_managed_attempt_is_bounded(owners, monkeypatch, outcome):
    committed(owners)
    connections, on_start = fake_connection(monkeypatch)
    owner = coordinator(owners)

    async def start(connection):
        first = len(connections) == 1
        assert connection.selection["goal_recovery"] is first
        connection.goal_negotiation_started = first
        if first:
            if outcome == "wrong":
                raise InvalidAppMessageError()
            if outcome == "timeout":
                raise TimeoutError()
            connection.goal_echo_eof = True
            raise AppConnectionEOFError()
        assert connections[0].closed
        if outcome == "twice":
            raise AppConnectionEOFError()

    on_start(start)

    async def run():
        try:
            request = owner.ensure_started(deadline=monotonic() + 5)
            if outcome == "legacy":
                assert (await request).client is connections[1].client
            else:
                with pytest.raises({"twice": AppConnectionEOFError, "wrong": InvalidAppMessageError,
                                    "timeout": TimeoutError}[outcome]):
                    await request
            assert len(connections) == (2 if outcome in {"legacy", "twice"} else 1)
        finally:
            await owner.close()
        assert all(connection.closed for connection in connections)

    asyncio.run(run())


@pytest.mark.parametrize("fault", ["before", "echo", "mismatch"])
def test_only_clean_echo_eof_marks_legacy(fault):
    profile = AppConnectionProfileV1.LOCAL_EXECUTION

    class Stream:
        sent = None

        async def send(self, payload):
            self.sent = payload

        async def receive(self):
            if fault == "before" or self.sent and fault == "echo":
                raise AppConnectionEOFError()
            return connection_hello(profile, service_instance_id="instance")

        async def close(self):
            pass

    async def run():
        client = RemoteAppClientV1(Stream(), profile=profile, session_thinking=True, goal_recovery=True)
        with pytest.raises(InvalidAppMessageError if fault == "mismatch" else AppConnectionEOFError):
            await client.start()
        assert client.goal_negotiation_started is (fault != "before")
        assert client.goal_echo_eof is (fault == "echo")
        assert client.execution_client is None

    asyncio.run(run())
