"""Opt-in offline probe of the Hosted terminal's single content reader."""

from __future__ import annotations

import asyncio
from dataclasses import replace

import pytest

from loushang.agent import synthetic_model_transport
from loushang.agent.types import AgentToolResult
from loushang.ai.event_stream.stream import AssistantMessageEventStream
from loushang.ai.types import TextPart, ToolCall
from loushang.appserver.local import LocalAppClientConnectionV1
from loushang.appserver.local_record import LocalConnectionDirectoryV1
from loushang.appserver.protocol import MuxCreateV1, MuxSelectorV1
from loushang.appservice.runtime import _Attachment, _SessionOwner
from loushang.coding.hosted.local import CodingLocalCommandV1
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.execution import direct_execution
from loushang.harnesstui.mux import controller
from loushang.harnesstui.mux.launch import bind_mux_connection_shell
from loushang.tui.input import InputEvent

from .test_hosted_execution import _message
from .test_hosted_local import _local_launch, _model


@pytest.mark.parametrize("with_tool", [False, True])
def test_burst(tmp_path, monkeypatch, with_tool):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "platform"))
    monkeypatch.setenv("LOUSHANG_TMPDIR", str(tmp_path / "scratch"))
    seen = []
    projected, queued, delivered, applied, batches, depths = [], [], [], [], [], []
    project = _SessionOwner._on_event
    write, read = _Attachment._put, _Attachment.read
    reduce = controller.reduce_events

    async def ingress(self, event):
        projected.append(event.cursor)
        await project(self, event)

    def enqueue(self, item):
        write(self, item)
        assert not self.lagged
        queued.append(item.event.cursor)
        depths.append(len(self.queue))

    def dequeue(self, **kwargs):
        items = read(self, **kwargs)
        delivered.extend(item.event.cursor for item in items)
        batches.append(len(items))
        return items

    def apply(state, items):
        reduce(state, items)
        if items:
            assert not state.snapshot_required
            assert state.active_window.last_cursor == items[-1].event.cursor
            applied.extend(item.event.cursor for item in items)

    monkeypatch.setattr(_SessionOwner, "_on_event", ingress)
    monkeypatch.setattr(_Attachment, "_put", enqueue)
    monkeypatch.setattr(_Attachment, "read", dequeue)
    monkeypatch.setattr(controller, "reduce_events", apply)

    fixture = tmp_path / "pyproject.toml"
    fixture.write_text('[project.scripts]\nprobe = "fixture:run"\n', encoding="utf-8")
    effects, results = [], []

    async def read_fixture(tool_call_id, params, signal=None, on_update=None):
        effects.append(tool_call_id)
        return AgentToolResult(content=[TextPart(type="text", text=fixture.read_text())], details=None)

    tool = ToolDefinition(
        name="read_fixture", description="Read the local fixture", label="Read",
        parameters={"type": "object", "properties": {}},
        execution=direct_execution(read_fixture), execution_mode="sequential",
    )

    @synthetic_model_transport
    async def model(_model, context, options=None):
        latest = context.messages[-1]
        if latest.role == "user":
            text = latest.content
            if not isinstance(text, str):
                text = "".join(p.text for p in text if isinstance(p, TextPart))
            seen.append(text)
            if with_tool and text == "burst":
                message = replace(
                    _message(), stop_reason="toolUse",
                    content=[ToolCall(type="toolCall", id="read-1", name="read_fixture", arguments={})],
                )
                stream = AssistantMessageEventStream()
                stream.push({"type": "done", "reason": "toolUse", "message": message})
                return stream
        else:
            results.append(
                latest.role == "toolResult" and not latest.is_error
                and any("fixture:run" in p.text for p in latest.content if isinstance(p, TextPart))
            )
            text = "burst"
        size = 480 if text == "burst" else 12
        answer = "文" * size
        message = replace(_message(), content=[TextPart(type="text", text=answer)])
        stream = AssistantMessageEventStream(max_queue_size=size + 4)
        stream.push({"type": "start", "partial": message})
        for char in answer:
            stream.push({"type": "text_delta", "content_index": 0, "delta": char, "partial": message})
        stream.push({"type": "done", "reason": "stop", "message": message})
        return stream

    async def run():
        launch = replace(_local_launch(tmp_path), session_discovery=True)
        command = CodingLocalCommandV1(launch, model=_model(), stream_fn=model, tools=[tool] if with_tool else [])
        directory = LocalConnectionDirectoryV1(launch.connection_root)
        connection = LocalAppClientConnectionV1(directory, launch.endpoint)
        shell = None
        try:
            await command.start()
            await connection.start()
            await connection.client.create_mux(MuxCreateV1("demo"))
            shell = bind_mux_connection_shell(product_id="coding")(
                connection, MuxSelectorV1(name="demo"),
                tuple((scope.scope, scope.fingerprint) for scope in connection.scopes),
            )
            await shell.start()
            for text in ["/new cwd Probe", "hello", "burst", "next"]:
                shell.handle(InputEvent(kind="text", text=text))
                shell.handle(InputEvent(kind="key", key="enter"))
                async with asyncio.timeout(30):
                    while True:
                        await shell.poll()
                        w = shell.state.active_window
                        if shell.state.snapshot_required or (
                            not shell.pending_actions and w and not w.running
                            and (text.startswith("/") or any(row.text == text for row in w.records))
                        ):
                            break
                        await asyncio.sleep(0.05)
                assert not shell.state.snapshot_required
                assert w.last_cursor == len(projected)
                assert projected == queued == delivered == applied == list(range(1, w.last_cursor + 1))
            assert seen == ["hello", "burst", "next"]
            assert effects == (["read-1"] if with_tool else [])
            assert results == ([True] if with_tool else [])
            assert [row.text for row in w.records if row.kind.value == "assistant"] == [
                "文" * 12, "文" * 480, "文" * 12,
            ]
            notices = [r.text for r in w.records if r.kind.value == "status" and r.text.startswith("Tool ")]
            assert notices == (
                ["Tool request started · tool", "Tool returned a result · tool"] if with_tool else []
            )
            if with_tool:
                await shell._controller.refresh_snapshot()
                current = shell.state.active_window
                assert current.last_cursor == w.last_cursor
                assert not any(r.text in notices for r in current.records)
                assert seen == ["hello", "burst", "next"] and effects == ["read-1"]
            assert 480 < len(applied)
            assert 1 < max(batches) <= 64
            print("events", len(applied), "peak", max(depths), "max_batch", max(batches),
                  "turns", len(seen), "tools", len(effects))
        finally:
            if shell:
                await shell.close()
            await connection.close()
            await command.close(retry_timeout=5)
            directory.close()

    asyncio.run(run())
