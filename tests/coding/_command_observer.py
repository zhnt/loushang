"""Independent local client for the hosted command reconnect test."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from loushang.appserver.execution.session_commands import SessionCommandInvocationV1
from loushang.appserver.local import LocalAppClientConnectionV1
from loushang.appserver.local_record import LocalConnectionDirectoryV1
from loushang.appserver.protocol import (
    MuxAttachV1,
    MuxSelectorV1,
    SessionSnapshotRequestV1,
)


async def observe(root: str, mux: str, member: str, key: str) -> None:
    directory = LocalConnectionDirectoryV1(Path(root))
    client = LocalAppClientConnectionV1(directory, "workspace")
    try:
        await client.start()
        attachment = await client.client.attach_mux(MuxAttachV1(MuxSelectorV1(mux_space_id=mux)))
        control = SessionSnapshotRequestV1(
            attachment.attachment_id, attachment.controller_generation, member,
        )
        execution = client.execution_client
        assert execution is not None
        result = await execution.control_command(
            control, execution.service_instance_id, SessionCommandInvocationV1("jobs", f"output {key}"),
        )
        assert result.data["tail"].strip() == "reconnect-marker"
        assert result.data["commands"][0]["status"] == "running"
        assert result.data["commands"][0]["id"] == key
    finally:
        await client.close()
        directory.close()


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(observe(*sys.argv[1:]), 6))
