"""Manual Phase 1 integration fixtures. Run with src and the checkout root on PYTHONPATH via scripts/dev/run_pytest.py."""

from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path
from typing import Any

import pytest

from loushang.harness.capabilities.graph_planning import CapabilityGraphPlanningError
from loushang.plugin.provider_runtime import (
    CapabilityBundleValue,
    CapabilityFacetBinding,
)
from tests.harness.capabilities import test_component_host as host
from tests.harness.capabilities import test_graph_binding as graph
from tests.harness.conftest import (
    published_synthetic_plugin as published_synthetic_plugin,
)

FROZEN = (
    "bb37fcc41df5484fb0a09405095c5ba3267a047e01cdf282422df6e57a7e3ef4",
    "fddf4c63bac49fe8afaeb6cc2d3b604d34b1955e2f2510a7fdafe37242b0fa3b",
)
DEFINITION = """from loushang.plugin import capability_provider, plugin_definition

@plugin_definition
def declare(builder):
    spec = capability_provider(
        capability="example.echo", provider_id="org.example.echo/default",
        contribution_id="echo-provider", implementation_version=1,
        facets=("echo",), contract=1, factory="provider.py:create_provider",
        disposer="provider.py:dispose_provider")
    builder.add(spec)
"""
PROVIDER = """from loushang.plugin.provider_runtime import CapabilityBundleValue, CapabilityFacetBinding

class Echo:
    closed = False
    releases = 0
    def echo(self, value):
        return value

async def create_provider(context):
    echo = Echo()
    echo.inputs = context.binding_inputs
    echo.original = CapabilityBundleValue((CapabilityFacetBinding("echo", echo),))
    return echo.original

def dispose_provider(bundle):
    echo = bundle.require("echo")
    assert bundle is echo.original
    echo.closed = True
    echo.releases += 1
"""


@pytest.mark.parametrize("frozen", [True, False])
def test_public_provider(tmp_path: Path, frozen: bool) -> None:
    parts = host._AUTHOR_GUIDE.read_text().split("```python\n")[1:3]
    sources = tuple(part.split("\n```")[0] for part in parts)
    assert tuple(hashlib.sha256(s.encode()).hexdigest() for s in sources) == FROZEN
    definition, provider = sources if frozen else (DEFINITION, PROVIDER)

    async def run() -> None:
        fx, owner = host._author_guide_fixture(
            tmp_path, definition_source=definition, provider_source=provider
        )
        try:
            assert not fx.package.dependency_lock.python_distributions
            journal = host._journal(tmp_path)
            component = host._host(journal, fx)
            decision = host._approve(
                journal,
                component.activation_subject(
                    fx.resolved,
                    owner_snapshot=fx.owner_snapshot,
                    trust_snapshot=fx.trust_snapshot,
                ),
            )
            prepared = component.prepare_component(
                fx.resolved,
                package=fx.package,
                decision_id=decision.decision_id,
                owner_snapshot=fx.owner_snapshot,
                trust_snapshot=fx.trust_snapshot,
            )
            runtime = graph.RuntimeCapabilityGraphRuntime(
                product_id="example",
                runtime_id="session:public",
                profile_fingerprint="f" * 64,
            )
            binder = graph.RuntimeCapabilityGraphBinder()
            await binder.bind(runtime, fx.plan, (prepared.binding,))
            prepared.commit_after_graph_publication()
            echo: Any = runtime.capture(requirement("example.echo", "echo")).require(
                "echo"
            )
            assert echo.echo("hello") == "hello" and not echo.closed
            if not frozen:
                assert echo.inputs == fx.resolved.binding_spec.binding_inputs
            await binder.dispose(runtime)
            assert echo.closed
            if not frozen:
                assert echo.releases == 1
        finally:
            owner.close()

    asyncio.run(run())


def requirement(
    name: str, facet: str, optional: bool = False
) -> graph.CapabilityRequirement:
    return graph.CapabilityRequirement(
        capability=name,
        facets=(facet,),
        compatible_contract=graph.CapabilityContractRange.exact(1),
        optional=optional,
    )


def test_scoped_dependencies() -> None:
    async def run() -> None:
        root = "example.consumer"
        dependencies = ("example.left", "example.right")
        facets = ("read", "write")
        definitions = tuple(
            graph._definition(n, facets=facets) for n in dependencies
        ) + (graph._definition(root),)
        providers = tuple(graph._provider(n, facets=facets) for n in dependencies)

        def plan_for(reqs):
            consumer = graph._provider(root, requirements=reqs)
            return consumer, graph._plan(
                product_id="example",
                roots=(root,),
                definitions=definitions,
                providers=(*providers, consumer),
            )

        with pytest.raises(CapabilityGraphPlanningError):
            plan_for((requirement(dependencies[0], "absent"),))
        consumer, plan = plan_for(
            tuple(requirement(n, "read") for n in dependencies)
            + (requirement("example.missing", "read", True),)
        )
        captured = []

        def create(context):
            captured.append(context)
            for n in dependencies:
                view = context.dependency(n)
                assert view.require("read") == n
                with pytest.raises(KeyError):
                    view.require("write")
            for n in ("example.missing", "example.undeclared"):
                with pytest.raises(KeyError):
                    context.dependency(n)
            return CapabilityBundleValue((CapabilityFacetBinding("value", root),))

        runtime = graph.RuntimeCapabilityGraphRuntime(
            product_id="example",
            runtime_id="session:dependencies",
            profile_fingerprint="e" * 64,
        )
        binder = graph.RuntimeCapabilityGraphBinder()
        await binder.bind(
            runtime,
            plan,
            (
                *(graph._binding(p, value=p.capability_id) for p in providers),
                graph._binding(consumer, create=create),
            ),
        )
        assert len(captured) == 1
        with pytest.raises(RuntimeError):
            captured[0].registrations.add(object())
        await binder.dispose(runtime)

    asyncio.run(run())


@pytest.mark.parametrize(
    "outcome", ["return object()", "raise ValueError('refused')", "commit"]
)
def test_failed_activation_retains_lock_with_one_cleanup_owner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, outcome: str
) -> None:
    marker = tmp_path / "activation.log"
    monkeypatch.setenv("LOUSHANG_COMPONENT_TEST_MARKER", str(marker))
    source = (
        host._provider_source("query")
        if outcome == "commit"
        else host._provider_source("query").replace(
            "    return CapabilityBundleValue(",
            f"    {outcome}\n    return CapabilityBundleValue(",
        )
    )

    async def run() -> None:
        fx = host._fixture(tmp_path, returned_facet="query", provider_source=source)
        journal = host._journal(tmp_path)
        component = host._host(journal, fx)
        subject = component.activation_subject(
            fx.resolved,
            owner_snapshot=fx.owner_snapshot,
            trust_snapshot=fx.trust_snapshot,
        )
        prepared = component.prepare_component(
            fx.resolved,
            package=fx.package,
            owner_snapshot=fx.owner_snapshot,
            trust_snapshot=fx.trust_snapshot,
            decision_id=host._approve(journal, subject).decision_id,
        )
        runtime = graph.RuntimeCapabilityGraphRuntime(
            product_id="coding",
            runtime_id="session:foreign",
            profile_fingerprint="f" * 64,
        )
        binder = graph.RuntimeCapabilityGraphBinder()
        if outcome == "commit":
            await binder.bind(runtime, fx.plan, (prepared.binding,))
            original = journal.transition_activation_use

            def fail_commit(*args, **kwargs):
                if kwargs.get("target_state") == "COMMITTED":
                    raise RuntimeError("commit failure")
                return original(*args, **kwargs)

            monkeypatch.setattr(journal, "transition_activation_use", fail_commit)
            with pytest.raises(RuntimeError, match="commit failure"):
                prepared.commit_after_graph_publication()
            await prepared.abort_uncommitted()
            assert marker.read_text().splitlines() == ["import", "create"]
            await binder.dispose(runtime)
            assert marker.read_text().splitlines() == ["import", "create", "dispose"]
        else:
            with pytest.raises(graph.CapabilityGraphBindingError):
                await binder.bind(runtime, fx.plan, (prepared.binding,))
            await prepared.abort_uncommitted()
            assert runtime.snapshot is None
            assert marker.read_text().splitlines() == ["import", "create"]
        assert journal.snapshot().activation_uses[0].state == "FAILED"
        realm = component._import_realm.snapshot().to_dict()
        assert realm["state"] == "clean" and realm["activeExecutionUseId"] is None
        assert realm["lockedPackages"] == [
            {
                "packageContentDigest": fx.package.content_digest,
                "pluginId": fx.package.manifest.name,
            }
        ]

    asyncio.run(run())


def test_public_reserved_provider(published_synthetic_plugin) -> None:
    from loushang.harness.plugin_authoring.builder import PluginDeclarationBuilder
    from loushang.plugin import PluginDefinitionBuilder
    from tests.harness.plugin_authoring import test_builder as builder

    group = builder._preflight_source_group(published_synthetic_plugin)
    reservation = group.reservations[0]
    payload = builder._payload(reservation)
    internal = PluginDeclarationBuilder(source_group=group)
    author = PluginDefinitionBuilder(internal)
    events = []

    def describe():
        events.append("describe")
        return payload.provider

    def validate(value):
        assert dict(value) == dict(payload.binding_inputs)
        events.append("configuration")

    def submit(name):
        author.add_reserved_provider(
            contribution_id=name,
            validate_configuration=validate,
            describe=describe,
            factory="provider.py:create_provider",
            disposer="provider.py:dispose_provider",
        )

    with pytest.raises(ValueError, match="unknown reservation"):
        submit("unknown")
    assert not events
    submit(reservation.contribution.contribution_id)
    assert events == ["configuration", "describe"]
    assert internal.build()[0].to_dict()["payload"] == payload.to_dict()


def test_wheel_report_uses_only_captured_facts(tmp_path: Path) -> None:
    from loushang.harness.plugin_authoring.data_wheel_validation import (
        validate_author_data_wheel,
    )
    from loushang.plugin import write_coding_data_skill_wheel
    from loushang.plugin.artifacts.wheels import archive
    from loushang.plugin.artifacts.wheels.inspection import InspectionLimits
    from loushang.plugin.authoring import wheel_report

    assert validate_author_data_wheel is wheel_report.validate_author_data_wheel
    calls: list[str] = []

    def profile(kind: str) -> str:
        calls.append(kind)
        return "test-skill"

    def install(path: Path) -> list[str]:
        calls.append(path.name)
        return ["install", str(path)]

    def report(path: Path) -> dict[str, object]:
        return validate_author_data_wheel(
            path,
            wheel_name=archive.AUTHORED_DATA_WHEEL_FILENAME_PATTERN,
            filename_limit=archive.AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
            maximum_bytes=archive.AUTHORED_DATA_WHEEL_MAX_BYTES,
            supported_kinds=frozenset({"skill"}),
            error_prefix="fixture",
            profile_name=profile,
            install_command=install,
            inspection_budget=InspectionLimits(),
        )

    path = tmp_path / "reviewpack-1-py3-none-any.whl"
    for source, code in (
        (tmp_path / "invalid", "filename_unsupported"),
        (path, "source_unsafe"),
    ):
        result = report(source)
        assert result["diagnostics"] == [{"code": f"fixture_{code}"}]
        assert {"pluginId", "version", "sha256", "targetInstallCommand"}.isdisjoint(
            result
        )
    broken = tmp_path / "broken-1-py3-none-any.whl"
    broken.write_bytes(b"not a wheel")
    rejected = report(broken)
    assert rejected["valid"] is False
    assert rejected["pluginId"] == "broken" and rejected["version"] == "1"
    assert rejected["sha256"] == hashlib.sha256(broken.read_bytes()).hexdigest()
    assert "targetInstallCommand" not in rejected and calls == []
    wheel = write_coding_data_skill_wheel(
        tmp_path,
        plugin_id="reviewpack",
        version="1",
        contribution_id="review-skill",
        skill_name="review",
        skill_document=b"# Review\n",
    )
    assert wheel == path
    accepted = report(wheel)
    assert calls == ["skill", wheel.name]
    assert accepted["profile"] == "test-skill"
    assert accepted["targetInstallCommand"] == ["install", str(wheel)]
    assert accepted["productAdmission"] == "not_checked"
