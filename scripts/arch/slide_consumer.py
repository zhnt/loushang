"""Manual 7C sample. Run alone with the managed pytest wrapper."""

import asyncio
import hashlib
import sys
from pathlib import Path
from xml.etree import ElementTree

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
    WORKSPACE_TOOL_REQUIREMENT,
)
from loushang.harness.capabilities.workspace_process_consumer import (
    WorkspaceProcessCapabilityConsumer,
)
from loushang.harness.capabilities.workspace_provider import (
    workspace_capability_provider_binding,
)
from loushang.harness.capabilities.workspace_tool_consumer import (
    WorkspaceToolCapabilityConsumer,
)
from loushang.harness.policy import PolicyDecision
from loushang.harness.tools.process_hosting import (
    ProcessExecutionScope,
    ScopeBoundProcessLauncher,
)
from loushang.harness.tools.workspace.edit_diff import apply_text_edits
from loushang.harness.tools.workspace.policy import PolicyEnforcementError
from loushang.harness.workspace.operations import LocalToolOperations, resolve_operation
from loushang.harness.workspace.process import (
    AuthorizedProcessLauncher,
    ProcessLaunchRequest,
)
from loushang.harness.workspace.process.host import ProcessHost
from loushang.harness.workspace.process.local import ProcessContainmentPlan

_DRAFT = """print('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450"><text x="70" y="90">Draft</text></svg>')"""
_FINAL = _DRAFT.replace("Draft", "Quarterly report")


def _request(root: Path, text: str) -> ProcessLaunchRequest:
    if text not in (_DRAFT, _FINAL):
        raise ValueError("unexpected slide source")
    return ProcessLaunchRequest(
        command=(sys.executable, "-I", "-S", "-c", text),
        cwd=str(root),
        effective_environment=(),
    )


class _Slides:
    """Local fixture policy and final request check. No OS sandbox claim."""

    def __init__(self, root: Path):
        self.allowed = False
        self.launches = 0
        self.requests = (_request(root, _DRAFT), _request(root, _FINAL))

    async def evaluate(self, subject):
        return (
            PolicyDecision.allow()
            if self.allowed
            else PolicyDecision.deny("slides blocked")
        )

    async def plan(self, request, *, execution_profile=None):
        if request not in self.requests:
            raise ValueError("unrecognized slide request")
        self.launches += 1
        return ProcessContainmentPlan(request)


async def _edit(operations, path):
    source = await resolve_operation(operations.read_text(path))
    if source != _DRAFT:
        raise ValueError("unexpected initial source")
    content = apply_text_edits(
        source,
        [{"oldText": "Draft", "newText": "Quarterly report"}],
        path=str(path),
    )
    await resolve_operation(operations.write_text(path, content))
    return content


async def _check(launcher: AuthorizedProcessLauncher, request, *, cancel=False):
    async with asyncio.timeout(15):
        handle = await launcher.start(request, correlation_id="slide-check")
        try:
            if cancel:
                raise asyncio.CancelledError
            await handle.close_stdin()
            data = bytearray()
            while chunk := await handle.read_stdout(4096):
                data.extend(chunk)
                assert len(data) <= 4096
            assert (await handle.wait()).return_code == 0
            root = ElementTree.fromstring(data)
            assert root.tag == "{http://www.w3.org/2000/svg}svg"
            return root.findtext("{http://www.w3.org/2000/svg}text")
        finally:
            await handle.close()


async def _exercise(root, mode):
    policy = _Slides(root)
    host = ProcessHost(max_processes=1)
    binder = RuntimeCapabilityGraphBinder()
    fingerprint = hashlib.sha256(b"slides-v1").hexdigest()
    runtime = RuntimeCapabilityGraphRuntime(
        product_id="slides",
        runtime_id="slides-session",
        profile_fingerprint=fingerprint,
    )
    try:
        binding = workspace_capability_provider_binding(
            operations=LocalToolOperations(),
            process_launcher=ScopeBoundProcessLauncher(
                scope=ProcessExecutionScope(policy_evaluator=policy),
                host=host,
                containment=policy,
            ),
            scope_instance_id=f"workspace:{root}",
            binding_input_fingerprint=fingerprint,
            provider_id="slides.workspace",
            source_id="slides-local",
        )
        plan = RuntimeCapabilityGraphPlanner().plan(
            CapabilityGraphPlanRequest(
                product_id="slides",
                roots=("harness.workspace",),
                definitions=(WORKSPACE_CAPABILITY_DEFINITION,),
                providers=(binding.provider,),
            )
        )
        await binder.bind(runtime, plan, (binding,))
        try:
            path = root / "slide.py"
            path.write_text(_DRAFT, encoding="utf-8")

            if mode == "none":
                return
            if mode == "edit":
                operations = (
                    WorkspaceToolCapabilityConsumer(
                        runtime.capture(WORKSPACE_TOOL_REQUIREMENT)
                    )
                    .apply()
                    .edit_operations
                )
                assert await _edit(operations, path) == _FINAL
                assert (
                    path.read_text(encoding="utf-8") == _FINAL and policy.launches == 0
                )
                return
            launcher = WorkspaceProcessCapabilityConsumer(
                runtime.capture(WORKSPACE_PROCESS_REQUIREMENT)
            ).launcher
            if mode == "check":
                policy.allowed = True
                before = path.stat().st_mtime_ns
                request = _request(root, path.read_text(encoding="utf-8"))
                assert await _check(launcher, request) == "Draft"
                assert policy.launches == 1 and path.stat().st_mtime_ns == before
                return
            edit = (
                WorkspaceToolCapabilityConsumer(
                    runtime.capture(WORKSPACE_TOOL_REQUIREMENT)
                )
                .apply()
                .edit_operations
            )

            async def current():
                return _request(root, await resolve_operation(edit.read_text(path)))

            with pytest.raises(PolicyEnforcementError, match="slides blocked"):
                await _check(launcher, await current())
            assert policy.launches == 0
            policy.allowed = True
            before = path.stat().st_mtime_ns
            assert await _check(launcher, await current()) == "Draft"
            assert path.stat().st_mtime_ns == before
            committed = await _edit(edit, path)
            assert committed == _FINAL and policy.launches == 1
            with pytest.raises(asyncio.CancelledError):
                await _check(launcher, await current(), cancel=True)
            assert path.read_text(encoding="utf-8") == committed
            path.write_text("changed externally", encoding="utf-8")
            with pytest.raises(ValueError, match="unexpected slide source"):
                await _check(launcher, await current())
            assert policy.launches == 2
            path.write_text(committed, encoding="utf-8")
            last = await current()
            assert await _check(launcher, last) == "Quarterly report"
        finally:
            await binder.dispose(runtime)
        with pytest.raises(RuntimeError, match="stale|disposed"):
            await _check(launcher, last)
        assert policy.launches == 3
    finally:
        await host.close()


@pytest.mark.parametrize("mode", ["none", "edit", "check", "combined"])
def test_slide_consumer(tmp_path, mode, monkeypatch):
    class BlockAdapters:
        def find_spec(self, fullname, path, target=None):
            if fullname == "loushang.harness.coding" or fullname.startswith(
                "loushang.harness.coding."
            ):
                raise AssertionError("optional adapters unavailable")
            return None

    monkeypatch.setattr(sys, "meta_path", [BlockAdapters(), *sys.meta_path])
    excluded = (
        "loushang.coding",
        "loushang.harness.coding",
        "loushang.harness.tools.workspace.import_graph",
        "loushang.harness.workspace.process._lsp_runtime",
    )
    assert not [name for name in sys.modules if name.startswith(excluded)]
    asyncio.run(_exercise(tmp_path, mode))
    assert not [name for name in sys.modules if name.startswith(excluded)]
