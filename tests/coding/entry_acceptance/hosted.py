"""Bind a single real local listener per scenario and count existing deliveries."""

import asyncio
from time import perf_counter

import pytest

from loushang.appserver.execution.model import ExecutionContentEventV1
from loushang.appserver.local import LocalAppServerV1
from loushang.appserver.local_record import (
    LocalConnectionDirectoryV1,
    LocalRecordScopeV1,
)
from loushang.appserver.protocol import MuxDetachV1

from ..test_hosted_interactive_goal import _managed
from .sample import Sample


def watch(scope, sample, binding, patch):
    def track(owner, method, name):
        original = getattr(owner, method)

        async def call(*args, **kwargs):
            if name == "command_control" and args[-1].name == "jobs":
                sample.counts["jobs"] += 1
            else:
                sample.counts[name] += 1
            result = await original(*args, **kwargs)
            if name in {"attachment", "execution"}:
                sample.listeners.add((len(binding._listeners), len(binding._content)))
                content = (
                    len(result)
                    if name == "attachment"
                    else sum(
                        isinstance(item, ExecutionContentEventV1) for item in result
                    )
                )
                if content:
                    sample.observe()
                    sample.counts[name + "_events"] += content
                if len(result) > content:
                    sample.counts["metadata"] += len(result) - content
            return result

        patch.setattr(owner, method, call)

    track(type(scope), "read_mux", "membership")
    track(type(scope), "snapshot_session", "session_snapshot")
    track(type(scope), "respond_interaction", "response")
    track(type(scope), "read_events", "attachment")
    track(type(scope), "read_event_frame", "attachment")
    track(type(scope), "start_turn", "legacy")
    port = type(scope.execution_client)
    track(port, "read_execution_events", "execution")
    track(port, "snapshot_execution_session", "snapshot")
    track(port, "control_command", "command_control")
    track(port, "submit_execution", "submit")


async def hosted(root, approve, entry, patch):
    start = perf_counter()
    async with _managed(
        root, settings_data={"tools": {"ask_tools": ["bash"]}}, interactive=True
    ) as managed:
        app, client, selector, address, binding, adapter, _ = managed
        sample = Sample(adapter.workspace, approve)
        sample.start = start
        sample.start_turn = False
        adapter.invoke_prepared_raw = sample.model
        identity = (await client.snapshot_session(address)).identity
        await client.detach_mux(
            MuxDetachV1(address.attachment_id, address.controller_generation)
        )
        watch(client, sample, binding, patch)
        await client.close()
        directory = LocalConnectionDirectoryV1(root / "connection")
        server = LocalAppServerV1(
            directory,
            "workspace",
            application_id="application",
            product_id="coding",
            scopes=(LocalRecordScopeV1(identity.scope, identity.scope_fingerprint),),
            scope_factory=app.open_client_scope,
            execution_scope_factory=app.open_client_scope,
            request_stop=lambda _: pytest.fail("unexpected stop"),
        )
        before = len(binding._listeners), len(binding._content)
        try:
            await server.start()
            if entry == "lmux":
                from .terminal import drive

                await drive(sample, directory, selector, identity)
            else:
                from .desktop import drive

                await drive(
                    sample,
                    root / "connection",
                    selector.name,
                    address.member_id,
                    identity.session_id,
                )
            async with asyncio.timeout(5):
                while server.connection_counts != (0, 0):
                    await asyncio.sleep(0.01)
            assert sample.listeners
            assert (len(binding._listeners), len(binding._content)) == before
            await binding._product_binding.wait_for_title()
            sample.verify(binding._product_binding.control)
            assert (
                sum(
                    counts.get("submit", 0) + counts.get("legacy", 0)
                    for _, _, counts in sample.times
                )
                == 3
            ), sample.times
            sample.mark("released")
        finally:
            await server.close()
            directory.close()
    return sample
