"""Manual PPT workspace checks with an exclusive file and a real process host."""

import asyncio
import sys
from contextlib import asynccontextmanager
from hashlib import sha256

import pytest

from loushang.harness.capabilities.graph_binding import RuntimeCapabilityGraphBinder
from loushang.harness.capabilities.graph_planning import (
    CapabilityGraphPlanRequest,
    RuntimeCapabilityGraphPlanner,
)
from loushang.harness.capabilities.graph_runtime import RuntimeCapabilityGraphRuntime
from loushang.harness.capabilities.workspace_contracts import (
    WORKSPACE_CAPABILITY_DEFINITION,
    WORKSPACE_PROCESS_REQUIREMENT,
)
from loushang.harness.capabilities.workspace_process_consumer import (
    WorkspaceProcessCapabilityConsumer,
)
from loushang.harness.capabilities.workspace_provider import (
    workspace_capability_provider_binding,
)
from loushang.harness.policy import PolicyDecision
from loushang.harness.tools.process_hosting import (
    ProcessExecutionScope,
    ScopeBoundProcessLauncher,
)
from loushang.harness.tools.workspace.policy import PolicyEnforcementError
from loushang.harness.workspace.operations import LocalToolOperations
from loushang.harness.workspace.process.host import ProcessHost
from loushang.harness.workspace.process.local import ProcessContainmentPlan
from loushang.ppt.document import parse_outline
from loushang.ppt.programming.check import check_pages, preflight_request
from loushang.ppt.programming.edit import EDIT, EditAttempt, Outcome, Revision

SOURCE = "Title\r\n\nHeading\r\nDraft\nTwo\nThree\nFour\nFive"
FINAL = SOURCE.replace("Draft", "Final")


class Workspace(LocalToolOperations):
    def __init__(self, root):
        self.root = root
        self.path = root / "outline.txt"
        self.path.write_bytes(SOURCE.encode())
        self.writes = self.reads = self.launches = 0
        self.admitted = False
        self.readable = True
        self.mode = "normal"
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    def read_text(self, path, *, newline=None):
        assert path == self.path and newline == ""
        if not self.readable:
            raise PermissionError
        self.reads += 1
        return super().read_text(path, newline=newline)

    async def write_text(self, path, content, *, newline=None):
        assert path == self.path and newline == ""
        self.writes += 1
        if self.mode == "partial":
            path.write_bytes(b"partial")
            raise OSError
        if self.mode == "before":
            raise OSError
        super().write_text(path, content, newline=newline)
        if self.mode == "after":
            raise OSError
        if self.mode == "delay":
            self.started.set()
            await self.release.wait()

    def walk_files(self, *args):
        raise AssertionError("unexpected scan")

    iterdir = walk_files

    async def evaluate(self, subject):
        return (
            PolicyDecision.allow() if self.admitted else PolicyDecision.deny("denied")
        )

    async def plan(self, request, *, execution_profile=None):
        assert self.admitted and request == preflight_request(self.root)
        self.launches += 1
        return ProcessContainmentPlan(request)


@asynccontextmanager
async def graph(work):
    host = ProcessHost(max_processes=1)
    binder = RuntimeCapabilityGraphBinder()
    fingerprint = sha256(b"ppt-test").hexdigest()
    runtime = RuntimeCapabilityGraphRuntime(
        product_id="ppt", runtime_id="ppt-check", profile_fingerprint=fingerprint
    )
    try:
        binding = workspace_capability_provider_binding(
            operations=work,
            process_launcher=ScopeBoundProcessLauncher(
                scope=ProcessExecutionScope(policy_evaluator=work),
                host=host,
                containment=work,
            ),
            scope_instance_id=f"workspace:{work.root}",
            binding_input_fingerprint=fingerprint,
            provider_id="ppt.workspace",
            source_id="ppt-probe",
        )
        plan = RuntimeCapabilityGraphPlanner().plan(
            CapabilityGraphPlanRequest(
                product_id="ppt",
                roots=("harness.workspace",),
                definitions=(WORKSPACE_CAPABILITY_DEFINITION,),
                providers=(binding.provider,),
            )
        )
        await binder.bind(runtime, plan, (binding,))
        yield runtime
    finally:
        try:
            assert not await binder.dispose(runtime)
        finally:
            await host.close()


@pytest.mark.parametrize("mode", ["none", "edit", "check", "combined"])
def test_selection(tmp_path, mode):
    async def exercise():
        work = Workspace(tmp_path)
        edit = mode in ("edit", "combined")
        check = mode in ("check", "combined")
        doc = parse_outline(SOURCE)
        async with graph(work) as runtime:
            if edit:
                lease = runtime.capture(EDIT)
                attempt = EditAttempt(
                    Revision.replace(work.root, SOURCE, "Draft", "Final")
                )
                doc = await attempt.commit(lease)
                assert attempt.outcome == Outcome.COMMITTED
                with pytest.raises(RuntimeError):
                    await attempt.commit(lease)
            if check:
                launcher = WorkspaceProcessCapabilityConsumer(
                    runtime.capture(WORKSPACE_PROCESS_REQUIREMENT)
                ).launcher
                with pytest.raises(PolicyEnforcementError):
                    await check_pages(doc, tmp_path, launcher)
                work.admitted = True
                assert await check_pages(doc, tmp_path, launcher) == 3
        if check:
            with pytest.raises(RuntimeError, match="disposed|stale"):
                await check_pages(doc, tmp_path, launcher)
        if edit:
            with pytest.raises(RuntimeError, match="disposed|stale"):
                await EditAttempt(
                    Revision.replace(work.root, FINAL, "Final", "Next")
                ).commit(lease)
        assert work.path.read_bytes() == (FINAL if edit else SOURCE).encode()
        assert (work.reads, work.writes, work.launches) == (
            int(edit),
            int(edit),
            int(check),
        )

    asyncio.run(exercise())
    assert not any(
        m.startswith(
            (
                "loushang.coding",
                "loushang.harness.coding",
                "loushang.harness.tools.workspace.import_graph",
                "pptx",
            )
        )
        for m in sys.modules
    )


@pytest.mark.parametrize("mode", ["before", "partial", "after", "delay"])
def test_settlement(tmp_path, mode):
    async def exercise():
        work = Workspace(tmp_path)
        work.mode = mode
        attempt = EditAttempt(Revision.replace(tmp_path, SOURCE, "Draft", "Final"))
        async with graph(work) as runtime:
            lease = runtime.capture(EDIT)
            if mode == "delay":
                task = asyncio.create_task(attempt.commit(lease))
                await asyncio.wait_for(work.started.wait(), 5)
                task.cancel()
                await asyncio.sleep(0)
                assert not task.done()
                work.release.set()
                with pytest.raises(asyncio.CancelledError):
                    await task
                assert attempt.outcome == Outcome.COMMITTED
                return
            with pytest.raises(OSError):
                await attempt.commit(lease)
            assert attempt.outcome == Outcome.UNKNOWN
            with pytest.raises(RuntimeError):
                await attempt.reconcile(lease)
        async with graph(work) as fresh:
            work.readable = False
            with pytest.raises(PermissionError):
                await attempt.reconcile(fresh.capture(EDIT))
            work.readable = True
            assert (
                await attempt.reconcile(fresh.capture(EDIT))
                == {
                    "before": Outcome.UNCHANGED,
                    "partial": Outcome.UNKNOWN,
                    "after": Outcome.COMMITTED,
                }[mode]
            )
            assert work.writes == 1

    asyncio.run(exercise())


def test_exact(tmp_path):
    for text, old in [("“word”", '"word"'), ("aaa", "aa"), ("Ｄ", "D")]:
        with pytest.raises(ValueError):
            Revision.replace(tmp_path, SOURCE.replace("Draft", text), old, "x")

    async def stale():
        work = Workspace(tmp_path)
        async with graph(work) as runtime:
            attempt = EditAttempt(Revision.replace(tmp_path, FINAL, "Final", "New"))
            with pytest.raises(ValueError, match="changed"):
                await attempt.commit(runtime.capture(EDIT))
            assert work.writes == 0

    asyncio.run(stale())


@pytest.mark.parametrize("mode", ["cancel", "oversized", "wrong-count"])
def test_process_fault(tmp_path, mode):
    async def exercise():
        work = Workspace(tmp_path)
        work.admitted = True
        entered = asyncio.Event()
        disposed = []

        class Probe:
            async def start(self, request, *, correlation_id):
                self.handle = await launcher.start(
                    request, correlation_id=correlation_id
                )
                return self

            async def write_stdin(self, data):
                assert data == b"5"
                if mode == "cancel":
                    entered.set()
                    await asyncio.Future()
                await self.handle.write_stdin(data)

            async def close_stdin(self):
                await self.handle.close_stdin()

            async def read_stdout(self, n):
                if mode == "oversized":
                    return b"!" * n
                return (await self.handle.read_stdout(n)).replace(b"3", b"4")

            async def wait(self):
                return await self.handle.wait()

            async def close(self):
                await self.handle.close()
                disposed.append(True)

        async with graph(work) as runtime:
            launcher = WorkspaceProcessCapabilityConsumer(
                runtime.capture(WORKSPACE_PROCESS_REQUIREMENT)
            ).launcher
            doc = parse_outline(SOURCE)
            task = asyncio.create_task(check_pages(doc, tmp_path, Probe()))
            if mode == "cancel":
                await asyncio.wait_for(entered.wait(), 5)
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
            else:
                with pytest.raises(ValueError, match="Preflight"):
                    await task
            assert disposed == [True] and work.launches == 1
            # A fresh explicit request must fit the original one-process budget.
            assert await check_pages(doc, tmp_path, launcher) == 3
            assert work.launches == 2

    asyncio.run(exercise())
