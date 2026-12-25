"""Manual non-live checks for ARD-024. Run with the managed pytest wrapper."""

import asyncio
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from loushang.coding.cli.application import run_cli
from loushang.coding.workflow.consumer import WorkflowConsumer
from loushang.coding.workflow.policy import PINS
from loushang.harness.capabilities.component_host import _PreparedComponentAttempt
from loushang.harness.cli.e2etesting import run_workflow_cli
from loushang.harness.e2etesting.loader import load_workflow


@pytest.fixture(autouse=True)
def private_workspace():
    previous = os.umask(0o077)
    try:
        with TemporaryDirectory(
            dir="/tmp" if os.name == "posix" else None
        ) as directory:
            yield Path(directory)
    finally:
        os.umask(previous)


@pytest.fixture
def workspace(private_workspace: Path, monkeypatch) -> Path:
    tmp_path = private_workspace
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "loushang-home"))
    monkeypatch.setenv("LOUSHANG_OFFLINE", "1")
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    return workspace


def invoke(root, selector="echo", path="case.json", json_output=True):
    stdout, stderr = io.StringIO(), io.StringIO()
    args = [f"--workflow-provider={selector}"] if selector else []
    args += ["--prompt-steps", path]
    if json_output:
        args += ["--mode", "json"]
    code = asyncio.run(
        run_cli(args, cwd=root, stdin=io.StringIO(), stdout=stdout, stderr=stderr)
    )
    return code, stdout.getvalue(), stderr.getvalue()


CASE = '{"backend":"plugin","steps":[{"prompt":"hello"}]}'


@pytest.fixture
def observed(monkeypatch):
    events = []
    original = _PreparedComponentAttempt._load_symbols

    def load(self):
        factory, dispose = original(self)
        if self.resolved.capability_id != "coding.workflow":
            return factory, dispose
        events.append(
            ("import", self.package.content_digest, self.reservation.activation_use_id)
        )

        def create(context):
            value = factory(context)
            maker = value.require("factory")
            opening = type(maker).__call__

            def tracked(instance):
                adapter = opening(instance)
                events.append(("open", adapter))
                prompt, close = adapter.run_prompt, adapter.close

                async def run_prompt(text):
                    events.append(("prompt", adapter))
                    return await prompt(text)

                def release():
                    close()
                    events.append(("close", adapter))

                adapter.run_prompt, adapter.close = run_prompt, release
                return adapter

            monkeypatch.setattr(type(maker), "__call__", tracked)
            return value

        def retire(bundle):
            dispose(bundle)
            events.append(("retire", bundle.require("factory").retired))

        return create, retire

    monkeypatch.setattr(_PreparedComponentAttempt, "_load_symbols", load)
    return events


def test_switch(workspace, observed, monkeypatch):
    files = [workspace / f"{i}.workflow.json" for i in range(3)]
    files[1].write_text(CASE.replace("plugin", "fake"))
    old = WorkflowConsumer.__init__
    leases = []

    def capture(self, session):
        old(self, session)
        leases.append(self.lease)
        files[2].write_text('{"steps":[{"abort":true}]}')

    monkeypatch.setattr(WorkflowConsumer, "__init__", capture)
    activations = set()
    for selector, expected in [("echo", "hello"), ("upper", "HELLO")]:
        files[0].write_text(CASE)
        files[2].write_text(CASE)
        code, output, error = invoke(workspace, selector, ".")
        assert code == 0, (error, output)
        cases = json.loads(output)["workflows"]
        assert [item["name"] for item in cases] == [item.stem for item in files]
        assert [item["steps"][0]["assistant_text"] for item in cases[::2]] == [
            expected,
            expected,
        ]
        assert [item[0] for item in observed] == [
            "import",
            "open",
            "prompt",
            "close",
            "open",
            "prompt",
            "close",
            "retire",
        ]
        assert observed[0][1] == PINS[selector] and observed[-1][1]
        activations.add(observed[0][2])
        assert observed[1][1] is not observed[4][1]
        assert observed[1][1].closed and observed[4][1].closed
        assert not leases[-1].is_current
        observed.clear()
    assert len(activations) == 2
    assert invoke(workspace, None, files[0].name)[0] == 1
    assert not observed
    assert invoke(workspace, None, files[1].name, False)[0] == 0


def test_transient_disposal(workspace, observed, monkeypatch):
    (workspace / "case.json").write_text(CASE)
    original = _PreparedComponentAttempt._dispose_value
    attempts = []

    async def fail_once(self, value, **kwargs):
        if self.resolved.capability_id == "coding.workflow":
            attempts.append(self)
            if len(attempts) == 1:
                raise RuntimeError("transient release")
        await original(self, value, **kwargs)

    monkeypatch.setattr(_PreparedComponentAttempt, "_dispose_value", fail_once)
    code, output, error = invoke(workspace)
    assert len(attempts) == 2 and attempts[0] is attempts[1], (
        len(attempts),
        error,
        output,
    )
    assert observed[-1] == ("retire", True)
    assert code == 1


@pytest.mark.parametrize(
    "source",
    [
        '{"backend":"plugin","steps":[{"prompt":"x","abort":false}]}',
        '{"backend":"plugin","steps":[{"prompt":"x","expect":{"events":[]}}]}',
        '{"backend":"plugin","steps":[{"prompt":"x","hold":true}]}',
        '{"backend":"plugin","steps":[{"prompt":"x","timeout_s":true}]}',
        '{"backend":"plugin","steps":[{"prompt":"x","timeout_s":1e300}]}',
        '{"backend":"plugin","steps":[{"prompt":"x","expect":{"queue":{}}}]}',
        '{"backend":"plugin","steps":[{"prompt":"x","expect":{"command":null}}]}',
        '{"backend":"plugin","steps":[{"prompt":"x","expect":{"files_exist":[]}}]}',
        '{"backend":"plugin","steps":[{"prompt":"x","prompt":"y"}]}',
        '{"backend":"fake","backend":"plugin","steps":[{"prompt":"x"}]}',
        "backend: plugin\nsteps:\n  - prompt: hello\n    prompt: other",
        "backend: plugin\nsteps:\n  - prompt: hello\n    abort: false",
        "backend: plugin\nsteps:\n  - prompt: hello\n    expect:\n      events: []",
        'backend: plugin\nsteps:\n  - prompt: hi\n    expect: {"no_traceback":True,"no_traceback":False}',
        "backend: plugin\nsteps:\n  - prompt: hi\n    expect:\n      command: {}",
    ],
)
def test_refuse_before_conversion(tmp_path, source):
    path = tmp_path / ("a.json" if source.startswith("{") else "a.yaml")
    path.write_text(source)
    with pytest.raises(ValueError):
        load_workflow(path, strict=True)


def test_full_matrix_before_import(workspace, observed, monkeypatch):
    from loushang.coding.workflow import invocation

    def forbidden(*args):
        pytest.fail("admission before full validation")

    monkeypatch.setattr(invocation, "approve", forbidden)
    (workspace / "a.workflow.json").write_text(CASE)
    (workspace / "b.workflow.yaml").write_text(
        "backend: plugin\nsteps:\n  - prompt: x\n    expect:\n      events: []"
    )
    assert invoke(workspace, path=".")[0] == 1
    assert not observed
    with pytest.raises(ValueError):
        invocation.WorkflowInvocation(
            (
                "--workflow-provider=echo",
                "--prompt-steps",
                "x",
                "--workflow-provider=upper",
            )
        )
    with pytest.raises(ValueError):
        invocation.WorkflowInvocation(
            ("--workflow-provider=foo", "--prompt-steps", "x")
        )
    plan = invocation.WorkflowInvocation(
        ("--workflow-provider=echo", "--prompt-steps", "x")
    )
    with pytest.raises(ValueError):
        plan.builder(workspace, "x")
    with pytest.raises(ValueError):
        asyncio.run(plan.dispatch(workspace, Path("x"), None))


def test_policy_refusals(private_workspace, monkeypatch, observed):
    from contextlib import ExitStack
    from dataclasses import replace

    from loushang.coding.workflow import policy
    from loushang.harness.capabilities.consumer_requirements import (
        ProductCompositionAuthorityContext,
    )

    ctx = ProductCompositionAuthorityContext(
        product_id="coding",
        scope_id="session:probe",
        product_policy_revision="1",
        evaluated_at=policy.now(),
        owner_snapshots=(),
        trust_snapshots=(),
    )
    with monkeypatch.context() as change, ExitStack() as stack:
        change.setitem(policy.PINS, "echo", "0" * 64)
        with pytest.raises(ValueError, match="Unapproved"):
            policy.approve("echo", ctx, stack)
    for overrides in (
        {"facets": ("factory", "other")},
        {"compatible_contract": policy.CapabilityContractRange.exact(2)},
    ):
        with monkeypatch.context() as change, ExitStack() as stack:
            prepare = policy.prepare_capability_provider_candidate

            def altered(*args, prepare=prepare, overrides=overrides, **kwargs):
                candidate = prepare(*args, **kwargs)
                return replace(
                    candidate, provider=replace(candidate.provider, **overrides)
                )

            change.setattr(policy, "prepare_capability_provider_candidate", altered)
            with pytest.raises(ValueError):
                policy.approve("echo", ctx, stack)
    with ExitStack() as stack, pytest.raises((RuntimeError, ValueError)):
        policy.approve(
            "echo", replace(ctx, evaluated_at=ctx.evaluated_at - 7200000), stack
        )
    assert not observed


class Adapter:
    closed = 0

    async def run_prompt(self, text):
        return text

    def close(self):
        self.closed += 1


class Session:
    active = True

    def __init__(self, create):
        self.create = create

    def capture_host_product_consumer(self, requirement):
        return self

    def require_current_capability_component_activations(self):
        if not self.active:
            raise ValueError("stale")

    def require(self, facet):
        assert facet == "factory"
        return self.create


def test_malformed_and_stale():
    adapter = Adapter()
    adapter.run_prompt = None
    consumer = WorkflowConsumer(Session(lambda: adapter))
    with pytest.raises(TypeError), consumer.borrow():
        pytest.fail()
    with pytest.raises(RuntimeError, match="Reused"), consumer.borrow():
        pytest.fail()
    assert adapter.closed == 1
    with pytest.raises(TypeError):
        WorkflowConsumer(Session(None))
    with (
        pytest.raises(RuntimeError, match="no valid close"),
        WorkflowConsumer(Session(object)).borrow(),
    ):
        pytest.fail()
    adapter = Adapter()
    session = Session(lambda: adapter)
    with WorkflowConsumer(session).borrow() as borrowed:
        session.active = False
        with pytest.raises(ValueError, match="stale"):
            asyncio.run(borrowed.run_prompt("x"))
    assert adapter.closed == 1


@pytest.mark.parametrize("action", ["timeout", "cancel", "failure", "both"])
def test_settlement(tmp_path, action):
    path = tmp_path / "case.json"
    path.write_text('{"backend":"plugin","steps":[{"prompt":"x","timeout_s":0.05}]}')
    scenario = load_workflow(path, strict=True)
    trace = []

    class Slow:
        async def run_prompt(self, text):
            trace.append("start")
            if action == "failure":
                raise ValueError("primary error")
            if action in ("cancel", "both"):
                parent.cancel()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                trace.append("settled")
                if action == "timeout":
                    return "suppressed"
                raise

        def close(self):
            trace.append("close")
            if action in ("failure", "both"):
                raise ValueError("secondary error")

    class Plan:
        async def dispatch(self, *args):
            return (
                (scenario, scenario) if action in ("failure", "both") else (scenario,)
            )

        def borrow(self):
            return WorkflowConsumer(Session(Slow)).borrow()

        def release(self):
            trace.append("release")

    parent = None

    async def run():
        nonlocal parent
        parent = asyncio.current_task()
        return await run_workflow_cli(
            plan=Plan(),
            runtime=None,
            session=None,
            cwd=tmp_path,
            workflow_path=path,
            stdout=out,
            stderr=err,
            output_mode="json",
        )

    out, err = io.StringIO(), io.StringIO()
    code = asyncio.run(run())
    assert code == (130 if action == "cancel" else 1)
    assert trace == (
        ["start", "close", "release"]
        if action == "failure"
        else ["start", "settled", "close", "release"]
    )
    if action in ("cancel", "both"):
        assert "Interrupted" in err.getvalue()
    if action in ("failure", "both"):
        assert "secondary error" in err.getvalue()
    if action == "failure":
        assert "primary error" in out.getvalue()
    if action == "timeout":
        assert not json.loads(out.getvalue())["ok"]


def test_held_cleanup(tmp_path):
    events = []

    class Held:
        def subscribe(self, callback):
            def unsubscribe():
                events.append("unsubscribe")
                raise ValueError("detach failure")

            return unsubscribe

        async def prompt(self, text):
            await finished.wait()
            events.append("settled")

        def abort(self):
            events.append("abort")
            finished.set()

    finished = asyncio.Event()
    for name in ("a", "b"):
        (tmp_path / f"{name}.workflow.json").write_text(
            '{"steps":[{"prompt":"x","hold":true}]}'
        )
    out, err = io.StringIO(), io.StringIO()
    code = asyncio.run(
        run_workflow_cli(
            runtime=None,
            session=Held(),
            cwd=tmp_path,
            workflow_path=".",
            stdout=out,
            stderr=err,
        )
    )
    assert code == 1 and "detach failure" in err.getvalue()
    assert events == ["abort", "settled", "unsubscribe"]


def test_reversal(workspace, observed, monkeypatch):
    import subprocess
    import sys

    from loushang.coding.session.agent_session import AgentSession

    old = Path(os.environ["PLUGIN_BASELINE_SRC"]).resolve(strict=True)
    (workspace / "case.json").write_text(CASE)
    (workspace / "fake.json").write_text(CASE.replace("plugin", "fake"))
    settings = workspace / ".loushang" / "settings.json"
    settings.parent.mkdir()
    settings.write_text('{"disabled_plugins":["coding.arch.default"]}')
    previous = settings.read_bytes()

    def baseline():
        subprocess.run(
            [
                sys.executable,
                "-c",
                """
from loushang.coding.cli.application import run_cli
import asyncio,io,sys
from pathlib import Path
assert Path(sys.modules['loushang'].__file__).is_relative_to(Path.cwd() / "src")
for filename, expected in (("case.json",1),("fake.json",0)):
    err = io.StringIO()
    status = asyncio.run(run_cli(["--prompt-steps",filename],cwd=sys.argv[1],stdin=io.StringIO(),stdout=io.StringIO(),stderr=err))
    assert status == expected, err.getvalue()
    if expected:
        assert "Unknown workflow backend" in err.getvalue()
""",
                str(workspace),
            ],
            cwd=old.parent,
            env={
                **os.environ,
                "PYTHONPATH": os.pathsep.join((str(old), str(old.parent))),
            },
            check=True,
        )

    baseline()
    roots = []
    original = AgentSession.prepare_model_call_runtime

    async def record(self):
        await original(self)
        roots.append(self._capability_composition_inputs.resolved_providers.roots)

    monkeypatch.setattr(AgentSession, "prepare_model_call_runtime", record)
    code, output, error = invoke(workspace, json_output=False)
    assert code == 0 and "PASS" in output, error
    assert "coding.workflow" in roots[-1]
    roots.clear()
    observed.clear()
    assert invoke(workspace, None)[0] == 1
    assert roots and all("coding.workflow" not in items for items in roots)
    assert not observed
    baseline()
    assert settings.read_bytes() == previous
