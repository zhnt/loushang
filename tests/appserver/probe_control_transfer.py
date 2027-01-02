"""Drop an acknowledgement or the authenticated destination during a real handoff."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import pytest

from loushang.appserver.framing import _SizedFramedStream
from loushang.appserver.handoff.client import exchange
from loushang.appserver.local import LocalAppClientConnectionV1, open_activity_stream
from loushang.appserver.local_record import LocalConnectionDirectoryV1
from loushang.appserver.protocol import AppServiceError, MuxAttachV1, MuxSelectorV1


async def _child():
    directory = LocalConnectionDirectoryV1(Path.cwd() / "service")
    connection = LocalAppClientConnectionV1(directory, "local", activity=True)
    try:
        await connection.start()
        intro = connection.activity

        async def consent(pid, name):
            assert name == "dev" and pid == os.getppid()

        name = await exchange(
            await open_activity_stream(intro.endpoint), intro.value,
            consent, code=sys.stdin.readline().strip(),
        )
        attached = await connection.client.attach_mux(MuxAttachV1(MuxSelectorV1(name=name)))
        assert attached.controller_generation == 2
        assert await connection.client.list_muxes()
    finally:
        await connection.close()
        directory.close()


if __name__ == "__main__":
    asyncio.run(_child())
    raise SystemExit


@pytest.mark.parametrize("fault", ["lost_k", "target_eof"])
def test_original_connection_never_takes_back_control(tmp_path, monkeypatch, fault):
    from tests.appserver.probe_service_activity import _live

    async def run():
        async with _live(tmp_path) as (client, attached, server, directory, _, _, owner, _, selector):
            owner._timeout = 5
            child = await asyncio.create_subprocess_exec(
                sys.executable, str(Path(__file__).resolve()), cwd=tmp_path,
                env={"PYTHONPATH": str(Path("src").resolve())}, stdin=asyncio.subprocess.PIPE,
            )
            control = client.activity
            sent = []
            original_send = _SizedFramedStream.send
            attach = type(owner._service).attach_mux
            destination = None

            async def intercept(self, data):
                if data == b"K":
                    sent.append(True)
                    if fault == "lost_k":
                        raise ConnectionError()
                await original_send(self, data)

            async def pause(self, request):
                value = await attach(self, request)
                if fault == "target_eof":
                    peer = next(item for item in server._peers if item._scope is destination)
                    child.kill()
                    # Release the provisional snapshot on transport loss before scope teardown.
                    while not peer._sharing._closed:
                        await asyncio.sleep(0)
                return value

            def show(code):
                child.stdin.write((code + "\n").encode())

            async def consent(pid, name):
                nonlocal destination
                assert name == "dev" and pid == child.pid
                destination = next(s for s in owner._scopes if s._incoming is not None)

            monkeypatch.setattr(_SizedFramedStream, "send", intercept)
            monkeypatch.setattr(type(owner._service), "attach_mux", pause)
            try:
                with pytest.raises(AppServiceError):
                    await exchange(
                        await open_activity_stream(control.endpoint), control.value, consent,
                        attachment=attached.attachment_id,
                        generation=attached.controller_generation, show=show,
                    )
                status = await child.wait()
                assert (status == 0) == (fault == "lost_k")
                assert sent == ([True] if fault == "lost_k" else [])
                while owner._controllers:
                    await asyncio.sleep(0)
                assert not owner._offers.pending and not owner._service._attachments
                with pytest.raises(AppServiceError):
                    await client.client.attach_mux(MuxAttachV1(selector))
                monkeypatch.setattr(type(owner._service), "attach_mux", attach)
                fresh = LocalAppClientConnectionV1(directory, "local")
                try:
                    await fresh.start()
                    await fresh.client.attach_mux(MuxAttachV1(selector))
                finally:
                    await fresh.close()
            finally:
                if child.returncode is None:
                    child.kill()
                    await child.wait()

    asyncio.run(asyncio.wait_for(run(), 24))
