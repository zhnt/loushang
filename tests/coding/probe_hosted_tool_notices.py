"""Opt-in checks of the live projection and execution snapshot cut."""

import asyncio
from datetime import datetime, timezone

from loushang.ai.types import ToolResultMessage, UserMessage
from loushang.appserver.protocol import SessionEventKindV1
from loushang.coding.hosted.execution import CodingHostedExecutionSessionV1
from loushang.harness.events.types import RuntimeEvent

from .test_hosted_execution import _binding


def test_ephemeral_feedback_keeps_the_cached_history_cut(tmp_path, monkeypatch):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "platform"))
    monkeypatch.setenv("LOUSHANG_TMPDIR", str(tmp_path / "scratch"))

    async def run():
        binding, session = await _binding(tmp_path, persist=True)
        manager = session.session_manager
        for n in range(128):
            await manager.append_message(UserMessage("user", f"line {n}", float(n + 1)))
        hosted = CodingHostedExecutionSessionV1(binding)
        legacy, execution, scans = [], [], []
        hosted.subscribe(legacy.append)
        hosted.subscribe_execution_content(execution.append)
        number = 0

        async def emit(kind, **values):
            nonlocal number
            number += 1
            event = RuntimeEvent(
                str(number), kind, "probe", number, datetime.now(timezone.utc),
                {"type": kind, **values},
            )
            await hosted._on_runtime_event(event)

        try:
            await emit("agent_start")
            before = (await hosted.snapshot_execution()).source
            assert len(before.records) > 1
            data = manager.session_file.read_bytes()
            source = type(hosted._binding)
            original = source.project_snapshot

            def count(self):
                scans.append(number)
                return original(self)

            monkeypatch.setattr(source, "project_snapshot", count)
            await emit("tool_execution_start", tool_call_id="private", tool_name="read", args={"private": 1})
            await emit("tool_execution_update", partial_result="private")
            await emit("tool_execution_end", result="private")
            for name, code in [("read", ""), ("private", "failure"), ("bash", "tool_call_superseded")]:
                result = ToolResultMessage(
                    "toolResult", "private", name, [], bool(code), 1, {"code": code, "private": "secret"},
                )
                await emit("message_end", message=result)
            for _ in range(30):
                await emit("tool_execution_start", tool_call_id="private", tool_name="private")
            after = (await hosted.snapshot_execution()).source
            assert not scans
            assert after.cursor == before.cursor + 17
            assert before.records == after.records and before.revision == after.revision
            assert legacy == [item.source for item in execution]
            assert [item.cursor for item in legacy] == list(range(1, after.cursor + 1))
            assert all(item.kind is SessionEventKindV1.STATUS for item in legacy[1:])
            assert [item.text for item in legacy[1:5]] == [
                "Tool request started · read", "Tool returned a result · read",
                "Tool returned an error · tool", "Tool request superseded · bash",
            ]
            assert "omitted" in legacy[-1].text
            assert "private" not in str(legacy) and "secret" not in str(legacy)
            await emit("agent_end")
            assert scans == [number]
            assert (await hosted.snapshot()).records == before.records
            assert manager.session_file.read_bytes() == data
            await emit("agent_start")
            await emit("tool_execution_start", tool_name="edit")
            assert legacy[-1].text == "Tool request started · edit"
        finally:
            await hosted.close()

    asyncio.run(run())
