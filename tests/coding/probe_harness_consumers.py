"""Explicit offline 11B checks. No installed service or live model required."""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import replace

import pytest

from loushang.harness.approval import DenyApprovalResolver, InteractiveApprovalResolver
from loushang.harness.session.approval_interaction import bind_resume_permissions
from loushang.harness.session.bootstrap_services import (
    construction_cleanup_for_manager,
    retain_session_disposal,
)
from loushang.harness.transcript.resume_contracts import (
    CodingResumeInputLookupQueryV1,
    observe_coding_resume_input,
)

from .test_hosted_interactive_goal import _chat, _managed


def test_exact_cleanup_and_retry():
    from loushang.harness.session._cleanup import retain_session_construction_failure

    class Manager:
        def __eq__(self, other):
            return True

    class Candidate:
        session_manager = Manager()
        calls = 0

        async def dispose(self):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("not settled")

    async def exercise():
        for handoff in (False, True):
            candidate = Candidate()
            if handoff:
                retry = retain_session_disposal(candidate)
            else:
                error = retain_session_construction_failure(ValueError("failed"), candidate)
                assert construction_cleanup_for_manager(error, Manager()) is None
                retry = construction_cleanup_for_manager(error, candidate.session_manager)
                assert retry is not None
            with pytest.raises(RuntimeError, match="not settled"):
                await retry()
            await asyncio.gather(retry(), retry())
            await retry()
            assert candidate.calls == 2

    asyncio.run(exercise())


def test_detached_read_observes_once_without_a_writer():
    query = CodingResumeInputLookupQueryV1("one", "1" * 64)
    changed = replace(query, record_digest="2" * 64)
    calls = []

    def read():
        calls.append(None)
        return ()

    def observe(reader, retained):
        return observe_coding_resume_input(
            reader, query, current_session_id="session", retained=retained,
        ).status

    assert observe(read, query) == "unknown"
    assert observe(read, changed) == "conflict"
    assert len(calls) == 2

    def fail():
        raise ValueError("ambiguous")

    def interrupted():
        raise OSError("reader failed")

    assert observe(fail, changed) == "unknown"
    with pytest.raises(OSError, match="reader failed"):
        observe(interrupted, None)


def test_resume_permission_write_failure_never_changes_session():
    calls = []

    class Settings:
        def get_permission_profile_snapshot(self):
            return "unchanged"

        def set_permission_profile(self, profile_id, *, scope):
            calls.append((profile_id, scope))
            raise OSError("write failed")

    resolver = InteractiveApprovalResolver(fallback=DenyApprovalResolver())
    profile, apply = bind_resume_permissions(resolver, Settings())
    assert profile() == "unchanged"
    with pytest.raises(OSError, match="write failed"):
        asyncio.run(apply("set-profile:user:cautious"))
    assert profile() == "unchanged"
    assert calls == [("cautious", "user")]


@pytest.mark.skipif(sys.platform != "linux", reason="Managed transcript fixture")
@pytest.mark.parametrize("blocked", [False, True])
def test_managed_first_turn_tools(standalone_workspace, monkeypatch, blocked):
    """Contrast a cold catalog with the actual first model input and file effect."""
    for key, folder in (
        ("HOME", "home"), ("USERPROFILE", "home"), ("LOUSHANG_HOME", "platform"),
        ("LOUSHANG_TMPDIR", "scratch"),
    ):
        monkeypatch.setenv(key, str(standalone_workspace / folder))
    (standalone_workspace / "home").mkdir()

    async def probe():
        async with _managed(standalone_workspace, blocked=blocked) as managed:
            _, client, _, address, hosted, adapter, _ = managed
            target = adapter.workspace / "first.txt"
            execution = client.execution_client
            session = hosted._product_binding.control
            requests = []
            results = {}
            path = str(target)
            root = str(adapter.workspace)
            actions = [
                ("write", {"path": path, "content": "first turn\n"}),
                ("read", {"path": path}),
                ("ls", {"path": root}),
                ("find", {"path": root, "pattern": "first.txt"}),
                ("grep", {"path": root, "pattern": "first turn"}),
                ("edit", {"path": path, "edits": [{"oldText": "first turn", "newText": "verified"}]}),
                ("bash", {"cwd": root, "command": "cat first.txt"}),
            ]
            if blocked:
                actions = actions[:1]

            async def catalog():
                previous = session.get_active_tool_names()
                result = await execution.session_command_catalog(
                    address, execution.service_instance_id, "",
                )
                assert previous == session.get_active_tool_names()
                return {entry.name for entry in result.commands}

            async def scripted_turn(request, prepared):
                prepared.payload_for_transport()
                names = {tool.name for tool in request.context.tools or ()}
                requests.append(names)
                for message in request.context.messages:
                    if message.role == "toolResult":
                        results[message.tool_name] = (
                            message.is_error,
                            "".join(getattr(part, "text", "") for part in message.content),
                        )
                yield {"type": "response_start", "response_id": f"reply-{len(requests)}"}
                if len(requests) <= len(actions):
                    name, args = actions[len(requests) - 1]
                    assert name in names
                    yield {"type": "tool_call_start", "id": f"call-{name}", "name": name}
                    yield {"type": "tool_call_args_delta", "delta": json.dumps(args)}
                    yield {"type": "tool_call_done"}
                    yield {"type": "stop_reason", "stop_reason": "toolUse"}
                else:
                    yield {"type": "text_delta", "text": "observed"}
                    yield {"type": "stop_reason", "stop_reason": "stop"}
                yield {"type": "response_done"}

            adapter.invoke_prepared_raw = scripted_turn
            cold = await catalog()
            assert not requests
            await _chat(client, address, "11B-file")
            await hosted._product_binding.wait_for_title()
            warm = await catalog()
            print("tools command before/after", "tools" in cold, "tools" in warm)
            assert {"read", "write", "edit", "bash", "find", "grep", "ls"} <= requests[0]
            assert "tools" in warm
            assert target.exists() is not blocked
            assert set(results) == {name for name, _ in actions}
            if blocked:
                assert results["write"][0]
            else:
                for name, (error, output) in results.items():
                    assert not error, (name, output[:200])
                for name in ("read", "grep"):
                    assert "first turn" in results[name][1]
                for name in ("find", "ls"):
                    assert "first.txt" in results[name][1]
                assert target.read_bytes() == b"verified\n"
                assert "verified" in results["bash"][1]

    asyncio.run(probe())
