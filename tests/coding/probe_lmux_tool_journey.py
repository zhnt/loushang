"""Opt-in offline journey through a managed Coding session and the Hosted shell."""

import asyncio
import json
import sys

import pytest

from loushang.appserver.protocol import MuxDetachV1
from loushang.harnesstui.mux.shell import HostedMuxShellV1
from loushang.tui import RenderConstraints
from loushang.tui.input import InputEvent

from .probe_harness_consumers import _private_home
from .test_hosted_interactive_goal import _managed


@pytest.mark.skipif(sys.platform != "linux", reason="Managed workspace fixture")
@pytest.mark.parametrize("decision", ["approve", "deny"])
def test_managed_tool_journey(standalone_workspace, monkeypatch, decision):
    _private_home(standalone_workspace, monkeypatch)

    async def run():
        async with _managed(
            standalone_workspace, settings_data={"tools": {"ask_tools": ["bash"]}}, interactive=True,
        ) as managed:
            _, client, selector, address, hosted, adapter, _ = managed
            workspace = adapter.workspace
            manifest, target = workspace / "pyproject.toml", workspace / "sample.py"
            manifest.write_text('[project.scripts]\nexample = "sample:run"\n')
            target.write_text("def run():\n    return 1\n")
            actions = [
                ("read", {"path": str(manifest)}),
                ("grep", {"path": str(workspace), "pattern": "def run"}),
                ("edit", {"path": str(target), "edits": [{"oldText": "return 1", "newText": "return 2"}]}),
                ("bash", {
                    "cwd": str(workspace),
                    "command": "grep -q 'return 2' sample.py && echo checked >> checks.txt && cat checks.txt",
                }),
                ("ask_user", {"question": "Choose a direction", "options": [
                    {"id": "a", "label": "Gradual"}, {"id": "b", "label": "Rewrite"},
                ]}),
            ]
            calls, observed, inputs, decisions = [], {}, [], []

            async def model(request, prepared):
                prepared.payload_for_transport()
                latest = request.context.messages[-1]
                if latest.role == "user":
                    inputs.append(latest.content)
                for message in request.context.messages:
                    if message.role == "toolResult":
                        assert message.is_error == (message.tool_name == "bash" and decision == "deny")
                        observed[message.tool_name] = "".join(getattr(p, "text", "") for p in message.content)
                yield {"type": "response_start", "response_id": f"r-{len(calls)}-{len(inputs)}"}
                if len(calls) < len(actions):
                    name, args = actions[len(calls)]
                    assert name in {tool.name for tool in request.context.tools or ()}
                    calls.append(name)
                    yield {"type": "tool_call_start", "id": f"call-{name}", "name": name}
                    yield {"type": "tool_call_args_delta", "delta": json.dumps(args)}
                    yield {"type": "tool_call_done"}
                    yield {"type": "stop_reason", "stop_reason": "toolUse"}
                else:
                    yield {"type": "text_delta", "text": "Answer received"}
                    yield {"type": "stop_reason", "stop_reason": "stop"}
                yield {"type": "response_done"}

            adapter.invoke_prepared_raw = model
            identity = (await client.snapshot_session(address)).identity
            await client.detach_mux(MuxDetachV1(address.attachment_id, address.controller_generation))
            shell = HostedMuxShellV1(
                client, selector=selector, product_id="coding", scopes=((identity.scope, identity.scope_fingerprint),),
            )

            def send(text):
                shell.handle(InputEvent(kind="text", text=text))
                shell.handle(InputEvent(kind="key", key="enter"))

            async def complete(text):
                send(text)
                async with asyncio.timeout(30):
                    while True:
                        await shell.poll()
                        assert not shell.state.snapshot_required
                        window = shell.state.active_window
                        if window.pending_interaction_id and not decisions:
                            assert not (workspace / "checks.txt").exists()
                            shell.handle(InputEvent(kind="key", key="f2"))
                            for _ in range(20):
                                shell.screen.render(RenderConstraints(width=108, max_height=32))
                                if shell.screen.approval_presented():
                                    break
                                shell.handle(InputEvent(kind="key", key="pageDown"))
                            assert shell.screen.approval_presented()
                            assert "checks.txt" in window.pending_interaction_text
                            shell.handle(InputEvent(kind="key", key="escape"))
                            decisions.append(decision)
                            send("/" + decision)
                        if not shell.pending_actions and not window.running and any(
                            row.text == text for row in window.records
                        ):
                            return window
                        await asyncio.sleep(0.02)

            try:
                await shell.start()
                first = await complete("Check the sample")
                assert calls == [name for name, _ in actions]
                assert "sample:run" in observed["read"] and "def run" in observed["grep"]
                assert target.read_bytes() == b"def run():\n    return 2\n"
                assert decisions == [decision]
                effect = workspace / "checks.txt"
                if decision == "approve":
                    assert "checked" in observed["bash"] and effect.read_bytes() == b"checked\n"
                else:
                    assert not effect.exists()
                notices = [row.text for row in first.records if row.kind.value == "status"]
                outcome = "a result" if decision == "approve" else "an error"
                assert f"Tool returned {outcome} · bash" in notices
                assert "User choice requested" in notices
                assert not any("sample.py" in text or "return 2" in text for text in notices)
                await hosted._product_binding.wait_for_title()
                await shell.poll()
                send("/choice")
                async with asyncio.timeout(5):
                    while shell.pending_actions:
                        await asyncio.sleep(0.01)
                frame = shell.screen.render(RenderConstraints(width=100, max_height=24))
                assert "Choose a direction" in str(frame.lines)
                assert not shell.screen.approval_presented()
                assert len(inputs) == 1
                shell.handle(InputEvent(kind="key", key="escape"))
                second = await complete("I choose Gradual")
                assert not second.has_user_choice
                assert [r.text for r in second.records].count("Answer received") == 1
                assert len(inputs) == 2 and len(calls) == 5
            finally:
                await shell.close()

    asyncio.run(run())
