"""Manual fault injection for a single delegated foreground turn."""

import asyncio
import sys
from contextlib import asynccontextmanager
from dataclasses import replace

import pytest

from loushang.appserver.protocol import (
    AckV1,
    AttachedSessionV1,
    MuxAttachmentV1,
    MuxSpaceMemberV1,
    MuxSpaceV1,
    SessionIdentityV1,
    SessionSnapshotV1,
    TranscriptRecordKindV1,
    TranscriptRecordV1,
)
from loushang.ppt.delegation.outline import suggest_outline
from loushang.ppt.delegation.ports import CodingScope
from loushang.ppt.document import parse_outline


class Client:
    def __init__(self, mode):
        self.mode = mode
        self.events = []
        self.entered = asyncio.Event()

    async def create_mux(self, request):
        self.mux = MuxSpaceV1("dedicated", request.name, 1)
        return self.mux

    async def open_member(self, request):
        spec = request.session
        assert spec.session_id is None and spec.product_id == "coding"
        identity = SessionIdentityV1(
            "coding", spec.continuity_id, "session", spec.scope, spec.scope_fingerprint
        )
        self.initial = SessionSnapshotV1(identity, spec.title, 0, 1, False)
        self.member = MuxSpaceMemberV1("member", identity, spec.title, 1)
        self.mux = replace(self.mux, members=(self.member,), revision=2)
        return self.mux

    async def attach_mux(self, request):
        return MuxAttachmentV1(
            "attachment", self.mux, 1, (AttachedSessionV1(self.member, self.initial),)
        )

    async def start_turn(self, request):
        self.events.append("start")
        self.prompt = request.text
        self.entered.set()
        if self.mode.startswith("cancel"):
            await asyncio.Future()
        return AckV1()

    async def snapshot_session(self, request):
        reply = "Title\n\nHeading\nPoint"
        if self.mode == "overflow":
            reply = "Title" + "".join(
                "\n\nHeading" + "\n" + ("\n".join(["a" * 100] * 12)) for _ in range(11)
            )
            parse_outline(reply)
        identity = self.initial.identity
        if self.mode == "drift":
            identity = replace(identity, session_id="other")
        return replace(
            self.initial,
            identity=identity,
            records=(
                TranscriptRecordV1(TranscriptRecordKindV1.USER, self.prompt),
                TranscriptRecordV1(TranscriptRecordKindV1.ASSISTANT, reply),
            ),
        )

    async def interrupt_turn(self, request):
        self.events.append("interrupt")
        return AckV1()

    async def detach_mux(self, request):
        self.events.append("detach")
        if self.mode == "cancel-cleanup":
            raise RuntimeError("detach failed")
        return AckV1()

    async def close_mux(self, request):
        self.events.append("close")
        return AckV1()


@pytest.mark.parametrize(
    "mode", ["drift", "overflow", "unconfirmed", "cancel", "cancel-cleanup"]
)
def test_fault(mode):
    async def exercise():
        client = Client(mode)

        @asynccontextmanager
        async def scope():
            try:
                yield CodingScope(
                    client, "a" * 64, lambda *_: True, lambda *_: mode != "unconfirmed"
                )
            finally:
                client.events.append("shutdown")

        task = asyncio.create_task(suggest_outline("q" * 3500, scope))
        if mode.startswith("cancel"):
            await asyncio.wait_for(client.entered.wait(), 3)
            task.cancel()
            with pytest.raises(asyncio.CancelledError) as err:
                await task
            if mode == "cancel-cleanup":
                assert isinstance(err.value.__cause__, RuntimeError)
        else:
            with pytest.raises(ValueError, match="snapshot|Unconfirmed"):
                await task
        assert client.events == ["start", "interrupt", "detach", "close", "shutdown"]

    asyncio.run(exercise())
    assert not any(
        name.startswith(("loushang.coding", "loushang.apphost", "pptx"))
        for name in sys.modules
    )
