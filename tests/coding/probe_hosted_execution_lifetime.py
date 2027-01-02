"""Explicit 11H2 offline probes. Real Managed execution with a scripted transport."""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import replace

import pytest

from loushang.appserver.execution.model import (
    ExecutionErrorCodeV1,
    ExecutionServiceErrorV1,
    ExecutionStatusV1,
)
from loushang.appserver.protocol import AppServiceError, MuxAttachV1

from .probe_harness_consumers import _private_home
from .test_hosted_interactive_goal import _managed

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Managed Linux session")


@pytest.mark.parametrize("case", ["detach", "interrupt", "timeout", "unattended"])
def test_original_execution_and_process_lifetime(standalone_workspace, monkeypatch, case):
    _private_home(standalone_workspace, monkeypatch)
    unattended = case == "unattended"
    settings = {"tools": {"ask_tools": ["bash"]}} if unattended else None
    processes = []
    spawn = asyncio.create_subprocess_exec

    async def observe_spawn(*args, **kwargs):
        process = await spawn(*args, **kwargs)
        if any("effects.txt" in str(arg) for arg in args):
            processes.append(process)
        return process

    monkeypatch.setattr(asyncio, "create_subprocess_exec", observe_spawn)

    async def scenario():
        async with _managed(
            standalone_workspace, settings_data=settings, interactive=unattended,
        ) as managed:
            app, client, selector, address, hosted, adapter, _ = managed
            workspace = adapter.workspace
            target = workspace / "effects.txt"
            release = workspace / "release"
            dispatch = asyncio.Event()
            answered = asyncio.Event()
            results = []
            if not unattended:
                dispatch.set()

            async def scripted(request, prepared):
                prepared.payload_for_transport()
                adapter.chat_calls += 1
                yield {"type": "response_start", "response_id": f"reply-{adapter.chat_calls}"}
                if adapter.chat_calls == 1:
                    await dispatch.wait()
                    args = {
                        "cwd": str(workspace),
                        "command": (
                            "printf x >> effects.txt; "
                            "while [ ! -e release ]; do sleep 0.05; done; "
                            "printf y >> effects.txt"
                        ),
                        "timeout": 1 if case == "timeout" else 20,
                    }
                    yield {"type": "tool_call_start", "id": "one", "name": "bash"}
                    yield {"type": "tool_call_args_delta", "delta": json.dumps(args)}
                    yield {"type": "tool_call_done"}
                    yield {"type": "stop_reason", "stop_reason": "toolUse"}
                else:
                    results.extend(
                        (msg.is_error, "".join(getattr(p, "text", "") for p in msg.content))
                        for msg in request.context.messages if msg.role == "toolResult"
                    )
                    answered.set()
                    yield {"type": "text_delta", "text": "tool observed"}
                    yield {"type": "stop_reason", "stop_reason": "stop"}
                yield {"type": "response_done"}

            adapter.invoke_prepared_raw = scripted
            first = client.execution_client
            instance = first.service_instance_id
            other = None
            try:
                async with asyncio.timeout(45):
                    # Drop the receipt after admission. The new scope knows only the submission.
                    await first.submit_execution(address, instance, "once", "append once")
                    if not unattended:
                        while not target.exists() or not target.stat().st_size:
                            assert not answered.is_set(), results
                            await asyncio.sleep(0.01)
                        assert target.read_bytes() == b"x"
                        assert len(processes) == 1 and processes[0].returncode is None
                    await client.close()
                    dispatch.set()
                    if case == "detach":
                        release.touch()
                    if case != "interrupt":
                        await answered.wait()

                    other = app.open_client_scope()
                    attached = await other.attach_mux(MuxAttachV1(selector))
                    current = replace(
                        address, attachment_id=attached.attachment_id,
                        controller_generation=attached.controller_generation,
                    )
                    port = other.execution_client
                    with pytest.raises((AppServiceError, ExecutionServiceErrorV1)):
                        await port.submit_execution(address, instance, "stale", "never")
                    assert await port.find_execution_by_submission(current, instance, "stale") is None
                    seen = await port.find_execution_by_submission(current, instance, "once")
                    identity = seen.state.execution_id
                    if case == "interrupt":
                        assert not seen.state.status.terminal
                        await port.interrupt_execution(current, instance, identity)
                    while not seen.state.status.terminal:
                        await asyncio.sleep(0.01)
                        seen = await port.get_execution(current, instance, identity)
                    duplicate = await port.submit_execution(current, instance, "once", "append once")
                    assert duplicate == seen
                    with pytest.raises(ExecutionServiceErrorV1) as conflict:
                        await port.submit_execution(current, instance, "once", "different")
                    assert conflict.value.code is ExecutionErrorCodeV1.SUBMISSION_CONFLICT
                    await hosted._product_binding.wait_for_title()
                    snapshot = await other.snapshot_session(current)
                    assert [row.text for row in snapshot.records].count("append once") == 1
                    if case == "interrupt":
                        assert seen.state.status is ExecutionStatusV1.INTERRUPTED
                    else:
                        assert seen.state.status is ExecutionStatusV1.SUCCEEDED
                        (failed, text), = results
                        assert failed is (case != "detach"), results
                        if case == "timeout":
                            assert "timed out" in text.lower()
                    if unattended:
                        assert not processes and not target.exists()
                    else:
                        process, = processes
                        assert process.returncode is not None
                        assert target.read_bytes() == (b"xy" if case == "detach" else b"x")
            finally:
                dispatch.set()
                release.touch()
                if other is not None:
                    await other.close()

    asyncio.run(scenario())
