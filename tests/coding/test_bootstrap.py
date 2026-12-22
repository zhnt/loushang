from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Literal

import pytest

import loushang.harness.package_product._coding_package_layout as _coding_package_layout
import loushang.harness.session.plugin_lifecycle._coding_lifecycle as _coding_lifecycle
import loushang.harness.session.plugin_lifecycle._coding_owner_generations as _coding_owner_generations
from loushang.ai.event_stream.stream import AssistantMessageEventStream
from loushang.ai.model import (
    AnthropicMessagesConfig,
    Capabilities,
    Endpoint,
    Model,
    Provider,
)
from loushang.ai.model.registry import ModelRegistry as AiModelRegistry
from loushang.ai.types import AssistantMessage, TextPart, ToolCall, Usage, UserMessage
from loushang.harness.package_product import _legacy_runtime as plugin_startup_runtime
from loushang.harness.tools.execution import direct_execution


def _ai_model_registry(
    *models: Model,
    endpoints: tuple[Endpoint, ...] = (),
) -> AiModelRegistry:
    providers: dict[str, Provider] = {}
    for endpoint in endpoints:
        provider = providers.get(
            endpoint.provider_id, Provider(id=endpoint.provider_id)
        )
        provider_endpoints = dict(provider.endpoints)
        provider_endpoints[endpoint.id] = endpoint
        providers[provider.id] = replace(provider, endpoints=provider_endpoints)
    for model in models:
        provider = providers.get(model.provider_id, Provider(id=model.provider_id))
        endpoint = provider.endpoints.get(model.endpoint_id) or Endpoint(
            id=model.endpoint_id,
            provider=model.provider_id,
            api=model.api or model.endpoint_id,
        )
        endpoint_models = dict(endpoint.models)
        endpoint_models[model.id] = model
        provider_endpoints = dict(provider.endpoints)
        provider_endpoints[endpoint.id] = replace(endpoint, models=endpoint_models)
        providers[provider.id] = replace(provider, endpoints=provider_endpoints)
    return AiModelRegistry.from_providers(providers)


def _model() -> Model:
    return Model(
        id="faux-model",
        name="Faux",
        provider="faux",
        endpoint="anthropic-messages",
        capabilities=Capabilities(
            reasoning=True,
            input=("text",),
            context_window=128000,
            max_tokens=4096,
        ),
    )


def _usage() -> Usage:
    return Usage(
        input=0,
        output=0,
        cache_read=0,
        cache_write=0,
        total_tokens=0,
        cost={},
    )


def _assistant_message(text: str) -> AssistantMessage:
    return AssistantMessage(
        endpoint="anthropic-messages",
        role="assistant",
        content=[TextPart(type="text", text=text)],
        api="anthropic-messages",
        provider="faux",
        model="faux-model",
        response_id=None,
        usage=_usage(),
        stop_reason="stop",
        error_message=None,
        timestamp=0.0,
    )


def _count_final_product_assembly(monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:
    from loushang.harness.capabilities.consumer_requirements import (
        ProductCompositionCompiler,
    )
    from loushang.harness.plugin_authoring.host import PluginDeclarationHost
    from loushang.harness.resources.plugins.selection import PluginSelection

    counts = {"selection": 0, "compilation": 0}
    resolve = PluginDeclarationHost.resolve
    compile_product = ProductCompositionCompiler.compile

    def counted_resolve(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        outcome = resolve(self, *args, **kwargs)
        if isinstance(outcome, PluginSelection):
            counts["selection"] += 1
        return outcome

    def counted_compile(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        counts["compilation"] += 1
        return compile_product(self, *args, **kwargs)

    monkeypatch.setattr(PluginDeclarationHost, "resolve", counted_resolve)
    monkeypatch.setattr(ProductCompositionCompiler, "compile", counted_compile)
    return counts


def _assistant_tool_call_message(
    tool_name: str = "calc", arguments: dict[str, object] | None = None
) -> AssistantMessage:
    return AssistantMessage(
        endpoint="test-endpoint",
        role="assistant",
        content=[
            ToolCall(
                type="toolCall",
                id="tc_1",
                name=tool_name,
                arguments=arguments or {"x": 1},
            )
        ],
        api="anthropic-messages",
        provider="faux",
        model="faux-model",
        response_id=None,
        usage=_usage(),
        stop_reason="toolUse",
        error_message=None,
        timestamp=0.0,
    )


def _stream_with_final_message(
    message: AssistantMessage,
) -> AssistantMessageEventStream:
    stream = AssistantMessageEventStream()
    stream.push({"type": "start", "partial": message})
    if message.content and isinstance(message.content[0], TextPart):
        stream.push({"type": "text_start", "content_index": 0, "partial": message})
        stream.push(
            {
                "type": "text_delta",
                "content_index": 0,
                "delta": message.content[0].text,
                "partial": message,
            }
        )
        stream.push(
            {
                "type": "text_end",
                "content_index": 0,
                "content": message.content[0].text,
                "partial": message,
            }
        )
    elif message.content and isinstance(message.content[0], ToolCall):
        stream.push({"type": "toolcall_start", "content_index": 0, "partial": message})
        stream.push(
            {
                "type": "toolcall_delta",
                "content_index": 0,
                "delta": '{"x": 1}',
                "partial": message,
            }
        )
        stream.push(
            {
                "type": "toolcall_end",
                "content_index": 0,
                "tool_call": message.content[0],
                "partial": message,
            }
        )
    stream.push({"type": "done", "reason": message.stop_reason, "message": message})  # type: ignore[typeddict-item]
    return stream


def _run_git(args: list[str], *, cwd) -> None:
    subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _runtime_footer(cwd: str) -> str:
    return f"Current date: {date.today().isoformat()}\nCurrent working directory: {cwd}"


def test_create_agent_session_uses_manager_header_as_agent_session_id(tmp_path) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.session.manager import SessionManager

    manager = asyncio.run(
        SessionManager.new(session_dir=tmp_path, cwd=str(tmp_path), persist=False)
    )

    session = create_agent_session(
        session_manager=manager,
        model=_model(),
    )

    assert session.session_manager is manager
    assert session.agent.session_id == manager.get_header().conversation_id
    assert session.get_model_selection() is not None
    assert session.get_model_selection().model_id == "faux-model"


def test_new_session_leaves_global_recovery_to_maintenance(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import loushang.coding.composition.bootstrap as coding_bootstrap
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.session.manager import SessionManager

    # Exercise the managed Coding lifecycle on hosts that also support the
    # direct Product route (for example, Linux CI).
    monkeypatch.setattr(
        coding_bootstrap.CodingFencedProductApplicationSelection,
        "acquire_direct_factory_for_session",
        lambda *args, **kwargs: None,
    )
    events: list[str] = []
    original_reconcile = (
        _coding_lifecycle.CodingPluginLifecycle.reconcile_retirements
    )
    original_complete = (
        _coding_lifecycle.CodingPluginLifecycle.complete_startup_recovery
    )

    def track_reconcile(self) -> None:
        events.append("reconcile")
        original_reconcile(self)

    def track_complete(self) -> None:
        events.append("complete")
        original_complete(self)

    monkeypatch.setattr(
        _coding_lifecycle.CodingPluginLifecycle,
        "reconcile_retirements",
        track_reconcile,
    )
    monkeypatch.setattr(
        _coding_lifecycle.CodingPluginLifecycle,
        "complete_startup_recovery",
        track_complete,
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )

    session = create_agent_session(session_manager=manager, model=_model())

    asyncio.run(session.dispose())
    assert events == []
    assert session.agent.session_id == manager.get_header().conversation_id


def test_explicit_worker_route_requires_materialized_transcript_before_product_selection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import loushang.coding.composition.bootstrap as coding_bootstrap
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_agent_session_runtime,
    )
    from loushang.coding.package.product_worker_ordinary_error import (
        CodingWorkerOrdinaryBootstrapError,
    )
    from loushang.coding.session.manager import SessionManager

    manager = asyncio.run(
        SessionManager.new(session_dir=tmp_path / "sessions", cwd=str(tmp_path))
    )
    assert not manager.is_persisted()

    def forbidden_selection(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("Unmaterialized Worker route selected Product")

    monkeypatch.setattr(
        coding_bootstrap.CodingFencedProductApplicationSelection,
        "acquire_direct_factory_for_session",
        forbidden_selection,
    )
    with pytest.raises(
        CodingWorkerOrdinaryBootstrapError,
        match="coding_worker_ordinary_transcript_not_materialized",
    ):
        create_agent_session(
            session_manager=manager,
            model=_model(),
            worker_candidate_plugin_id="review.worker",
        )
    prepared_manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "prepared-sessions",
            cwd=str(tmp_path),
            defer_materialization=False,
        )
    )
    assert prepared_manager.is_persisted()
    assert prepared_manager.get_session_file() is not None
    assert prepared_manager.get_session_file().is_file()
    with pytest.raises(
        CodingWorkerOrdinaryBootstrapError,
        match="coding_worker_ordinary_runtime_selection_invalid",
    ):
        create_agent_session_runtime(
            session_dir=tmp_path / "runtime-sessions",
            persist=False,
            worker_candidate_plugin_id="review.worker",
        )


@pytest.mark.parametrize("resource_policy_id", ("read-only", "standard"))
def test_create_agent_session_activates_and_reuses_package_product_runtime(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
    resource_policy_id: str,
) -> None:
    from typing import Any, cast

    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.composition.plan import CODING_PRODUCT_ID
    from loushang.coding.resources.catalog import (
        CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY,
        CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeBindingV1,
    )

    project = tmp_path / "project"
    project.mkdir()
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(project),
            persist=False,
        )
    )

    class Lifecycle:
        binding_id = "owner:coding-package"
        active = False

        def activate(self) -> None:
            self.active = True

    class Inventory:
        binding_id = "owner:coding-package"

    lifecycle = Lifecycle()
    inventory = Inventory()
    requests = []

    class Factory:
        def create(self, request):
            requests.append(request)
            return PackageProductRuntimeBindingV1(
                product_id=CODING_PRODUCT_ID,
                lifecycle=cast(Any, lifecycle),
                inventory=cast(Any, inventory),
                mode="enforced",
            )

    def forbid_default_materializer(**_options: object) -> None:
        raise AssertionError("Product runtime constructed a legacy materializer")

    monkeypatch.setattr(
        "loushang.harness.session.bootstrap_construction.resolve_session_package_install_root", forbid_default_materializer
    )
    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        package_product_runtime_factory=cast(Any, Factory()),
        composition_set="coding-minimal",
        resource_catalog_source_policy=(
            CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY
            if resource_policy_id == "read-only"
            else CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY
        ),
    )
    try:
        assert lifecycle.active
        assert len(requests) == 1
        assert requests[0].product_id == CODING_PRODUCT_ID
        assert requests[0].session_id == manager.get_header().conversation_id
        assert requests[0].cwd == str(project.resolve())
        assert session.package_product_binding_id == lifecycle.binding_id
        assert session.package_product_lifecycle_mode == "enforced"
        assert session._package_controller.product_lifecycle is lifecycle
        assert session._package_controller.product_inventory is inventory
        assert session._package_controller.get_package_materializer() is None
    finally:
        asyncio.run(session.dispose())


def test_product_base_missing_selected_manifest_cannot_fall_back(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import loushang.coding.composition.bootstrap as coding_bootstrap
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeActivationError,
        PackageProductRuntimeBindingV1,
    )

    project = tmp_path / "project"
    project.mkdir()
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project), persist=False
        )
    )
    events: list[str] = []

    class Lifecycle:
        binding_id = "owner:coding-package"
        active = False

        def activate(self) -> None:
            self.active = True

    class Inventory:
        binding_id = "owner:coding-package"

    class Factory:
        def create(self, _request):
            events.append("product_factory")
            return PackageProductRuntimeBindingV1(
                product_id="coding",
                lifecycle=Lifecycle(),  # type: ignore[arg-type]
                inventory=Inventory(),  # type: ignore[arg-type]
                mode="enforced",
                on_dispose=lambda: events.append("product_dispose"),
            )

    def reject_legacy(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("Product startup reached the legacy Plugin path")

    monkeypatch.setattr(
        coding_bootstrap, "prepare_managed_coding_base_plugin_assembly", reject_legacy
    )
    monkeypatch.setattr(
        "loushang.harness.session.bootstrap_construction.resolve_session_package_install_root", reject_legacy
    )
    with pytest.raises(PackageProductRuntimeActivationError) as failure:
        create_agent_session(
            session_manager=manager,
            model=_model(),
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "disabled"})
                )
            ),
            package_product_runtime_factory=Factory(),  # type: ignore[arg-type]
            composition_set="coding-standard",
        )
    assert failure.value.code == "package_product_manifest_reader_unavailable"
    assert events == ["product_factory", "product_dispose"]


def test_package_product_runtime_rejects_incompatible_resource_policy_before_effects(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import loushang.coding.composition.bootstrap as coding_bootstrap
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.resources.catalog import (
        CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY,
    )
    from loushang.coding.session.manager import SessionManager

    project = tmp_path / "project"
    project.mkdir()
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project), persist=False
        )
    )
    calls = {"legacy_assembly": 0, "factory": 0, "released": 0}

    def legacy_assembly(*_args: object, **_kwargs: object) -> None:
        calls["legacy_assembly"] += 1
        raise AssertionError("legacy Plugin assembly was reached")

    class Factory:
        def create(self, _request: object) -> None:
            calls["factory"] += 1
            raise AssertionError("Product factory was reached before exclusion")

        def dispose_unbound_runtime(self) -> None:
            calls["released"] += 1

    monkeypatch.setattr(
        coding_bootstrap,
        "prepare_managed_coding_base_plugin_assembly",
        legacy_assembly,
    )
    with pytest.raises(RuntimeError, match="cannot coexist with legacy Plugin inputs"):
        create_agent_session(
            session_manager=manager,
            model=_model(),
            package_product_runtime_factory=Factory(),  # type: ignore[arg-type]
            resource_catalog_source_policy=(
                CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY
            ),
        )
    assert calls == {"legacy_assembly": 0, "factory": 0, "released": 1}


@pytest.mark.parametrize("entrypoint", ("result", "from_services"))
def test_package_product_runtime_releases_unbound_lease_on_entry_preflight_error(
    monkeypatch: pytest.MonkeyPatch,
    entrypoint: str,
) -> None:
    from typing import Any, cast

    import loushang.coding.composition.bootstrap as coding_bootstrap

    releases: list[str] = []

    class Factory:
        def create(self, _request: object) -> None:
            raise AssertionError("Product factory was reached before preflight")

        def dispose_unbound_runtime(self) -> None:
            releases.append("released")

    def fail_preflight() -> None:
        raise RuntimeError("preflight failed")

    if entrypoint == "result":
        monkeypatch.setattr(coding_bootstrap, "create_services", fail_preflight)
        with pytest.raises(RuntimeError, match="preflight failed"):
            coding_bootstrap.create_agent_session_result(
                session_manager=cast(Any, object()),
                package_product_runtime_factory=cast(Any, Factory()),
            )
    else:
        agent_services = SimpleNamespace(
            extension_runner=SimpleNamespace(get_flag_values=fail_preflight),
            services=object(),
        )
        with pytest.raises(RuntimeError, match="preflight failed"):
            coding_bootstrap.create_agent_session_from_services(
                agent_services=cast(Any, agent_services),
                session_manager=cast(Any, object()),
                package_product_runtime_factory=cast(Any, Factory()),
            )
    assert releases == ["released"]


def test_package_product_runtime_rejects_supplied_peer_materializer(
    tmp_path: Path,
) -> None:
    from typing import Any, cast

    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.resources.catalog import (
        CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY,
    )
    from loushang.coding.session.manager import SessionManager

    project = tmp_path / "project"
    project.mkdir()
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project), persist=False
        )
    )

    class Factory:
        def create(self, _request: object) -> None:
            raise AssertionError("Product factory saw a peer materializer")

    with pytest.raises(RuntimeError, match="cannot coexist with legacy Plugin inputs"):
        create_agent_session(
            session_manager=manager,
            model=_model(),
            composition_set="coding-minimal",
            resource_catalog_source_policy=(
                CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY
            ),
            package_materializer=cast(Any, object()),
            package_product_runtime_factory=cast(Any, Factory()),
        )


@pytest.mark.parametrize("configured_input", ("package_roots", "plugin_sources"))
def test_package_product_runtime_rejects_configured_legacy_sources_before_effects(
    tmp_path: Path,
    configured_input: str,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.resources.catalog import (
        CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.resources.packages.source import PackageSourceConfig

    project = tmp_path / "project"
    project.mkdir()
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project), persist=False
        )
    )
    configured_value = (
        (PackageSourceConfig(source=str(tmp_path / "package")),)
        if configured_input == "package_sources"
        else (str(tmp_path / "package"),)
    )
    services = create_services(
        settings_manager=SettingsManager(
            ControlConfig(**{configured_input: configured_value})  # type: ignore[arg-type]
        )
    )

    class Factory:
        def create(self, _request: object) -> None:
            raise AssertionError("Product factory was reached before exclusion")

    with pytest.raises(RuntimeError, match="cannot coexist with legacy Plugin inputs"):
        create_agent_session(
            session_manager=manager,
            model=_model(),
            services=services,
            composition_set="coding-minimal",
            resource_catalog_source_policy=(
                CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY
            ),
            package_product_runtime_factory=Factory(),  # type: ignore[arg-type]
        )


def test_create_agent_session_keeps_runtime_approval_resolver(tmp_path) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.approval import (
        HeadlessApprovalResolver,
        InteractiveApprovalResolver,
    )

    resolver = InteractiveApprovalResolver(
        fallback=HeadlessApprovalResolver(mode="deny")
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path,
            cwd=str(tmp_path),
            persist=False,
        )
    )

    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        approval_resolver=resolver,
    )

    assert session._approval_resolver is resolver


def test_create_agent_session_binds_always_on_lsp_to_sandbox_scope(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.lsp import (
        INSPECT_SYMBOL_TOOL_NAME,
        LspServerDefinition,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.sandbox import SandboxExecutionRuntime

    class _NeverLauncher:
        async def start(self, *args, **kwargs):
            del args, kwargs
            raise AssertionError("LSP process startup must remain lazy")

    scopes = []

    def bind_process_launcher(self, scope):
        del self
        scopes.append(scope)
        return _NeverLauncher()

    monkeypatch.setattr(
        SandboxExecutionRuntime,
        "bind_process_launcher",
        bind_process_launcher,
    )
    project = tmp_path / "project"
    project.mkdir()
    services = create_services(
        settings_manager=SettingsManager(
            ControlConfig(capabilities={"coding.lsp": "always"})
        )
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(project),
            persist=False,
        )
    )

    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        services=services,
        lsp_definitions=(
            LspServerDefinition(
                id="python-test",
                command=("python-language-server", "--stdio"),
                language_extensions={"python": (".py",)},
            ),
        ),
        lsp_baseline_environment={"PATH": "/admitted/bin"},
    )

    assert INSPECT_SYMBOL_TOOL_NAME not in session.get_active_tool_names()
    assert len(scopes) == 1
    assert scopes[0].audit_sink is not None
    assert scopes[0].execution_profile_ceiling is not None
    assert Path(project).resolve() in (
        scopes[0].effective_execution_profile().readable_roots
    )
    asyncio.run(session.prepare_model_call_runtime())
    assert INSPECT_SYMBOL_TOOL_NAME in session.get_active_tool_names()
    asyncio.run(session.dispose())


def test_coding_session_mounts_workspace_and_rejects_process_cwd_outside_root(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.authorization import ExecutionAuthorizationError
    from loushang.harness.sandbox import SandboxSettings
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
    from loushang.harness.workspace.process import ProcessLaunchRequest

    async def scenario() -> None:
        workspace = tmp_path / "workspace"
        outside = tmp_path / "outside"
        workspace.mkdir()
        outside.mkdir()
        (workspace / "notes.txt").write_text("graph-backed", encoding="utf-8")
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(workspace),
            persist=False,
        )
        registry = WorkspaceToolRegistry()
        session = create_agent_session(
            session_manager=manager,
            model=_model(),
            tool_registry=registry,
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(sandbox=SandboxSettings(enabled=False))
                )
            ),
        )
        try:
            await session.prepare_model_call_runtime()
            read_tool = next(
                tool for tool in session.agent.tools if tool.name == "read"
            )
            read_result = await read_tool.execute(
                "workspace-read",
                {"path": "notes.txt"},
            )
            assert read_result.content[0].text == "graph-backed"
            first_generation = session._capability_graph_runtime.generation
            assert first_generation == 1
            await session.prepare_model_call_runtime()
            assert session._capability_graph_runtime.generation == first_generation
            snapshot = session._capability_graph_runtime.snapshot
            assert snapshot is not None
            assert snapshot.roots == (
                "harness.model_input",
                "harness.workspace",
            )
            nodes = {node.capability_id: node for node in snapshot.nodes}
            assert "coding.lsp" not in nodes
            assert session._deferred_tool_slot is not None
            assert session._deferred_tool_slot.state == "dormant"
            assert tuple(
                requirement.capability_id
                for requirement in nodes["harness.model_input"].requirements
            ) == ("harness.session",)
            assert nodes["harness.resources"].requirements == ()
            assert tuple(
                requirement.capability_id
                for requirement in nodes["harness.session"].requirements
            ) == ("harness.resources", "harness.workspace")
            assert nodes["harness.resources"].required_by == ("harness.session",)
            assert nodes["harness.workspace"].required_by == ("harness.session",)
            assert nodes["harness.session"].required_by == ("harness.model_input",)
            assert nodes["harness.workspace"].requirements == ()
            view = session.get_effective_runtime_view()
            assert tuple(node.capability_id for node in view.capabilities) == (
                "harness.resources",
                "harness.workspace",
                "harness.session",
                "harness.model_input",
            )
            with pytest.raises(ExecutionAuthorizationError, match="outside"):
                await session.get_workspace_process_launcher().start(
                    ProcessLaunchRequest(
                        command=("never-start",),
                        cwd=str(outside),
                        effective_environment=(),
                    ),
                    correlation_id="outside-workspace",
                )
        finally:
            await session.dispose()

    asyncio.run(scenario())


@pytest.mark.parametrize("initial_full", [False, True])
@pytest.mark.parametrize("managed_read_only", [False, True])
def test_full_session_execution_changes_files_commands_and_processes_immediately(
    tmp_path: Path, initial_full: bool, managed_read_only: bool,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.authorization import EffectiveExecutionProfile
    from loushang.harness.workspace.exec import ExecService
    from loushang.harness.workspace.process import ProcessLaunchRequest

    async def scenario() -> None:
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        outside = tmp_path / "outside"
        outside.mkdir()
        note = outside / "note.txt"
        note.write_text("outside", encoding="utf-8")
        settings = SettingsManager(global_settings_path=tmp_path / "user.json")
        if initial_full:
            settings.set_permission_profile("full_access", scope="user")
            settings = SettingsManager(global_settings_path=tmp_path / "user.json")
        service = ExecService(
            execution_profile=(
                EffectiveExecutionProfile(readable_roots=(tmp_path,), network="denied")
                if managed_read_only else None
            ),
        )
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=workspace, persist=False,
        )
        session = create_agent_session(
            session_manager=manager, model=_model(),
            services=create_services(settings_manager=settings, exec_service=service),
        )
        try:
            await session.prepare_model_call_runtime()
            tools = {tool.name: tool for tool in session.agent.tools}
            if not initial_full:
                with pytest.raises(PermissionError):
                    await tools["read"].execute("standard-outside", {"path": str(note)})
            settings.set_permission_profile("full_access")
            result = await tools["read"].execute("full-outside", {"path": str(note)})
            assert result.content[0].text == "outside"
            if managed_read_only:
                with pytest.raises(PermissionError):
                    await tools["write"].execute(
                        "managed-write", {"path": str(note), "content": "forbidden"},
                    )
            else:
                await tools["write"].execute(
                    "full-write", {"path": str(note), "content": "full"},
                )
                assert note.read_text(encoding="utf-8") == "full"
            shell_result = await session.execute_bash("echo full", cwd=str(outside))
            assert "full" in shell_result["output"]
            full_profile = session.get_exec_service().execution_profile
            assert full_profile is not None
            assert any(outside.is_relative_to(root) for root in full_profile.readable_roots)
            if managed_read_only:
                assert full_profile.writable_roots == ()
                assert full_profile.network == "denied"
            else:
                launcher = session.get_workspace_process_launcher()
                handle = await launcher.start(
                    ProcessLaunchRequest(
                        command=(sys.executable, "-c", "print('full-process')"),
                        cwd=str(outside), effective_environment=(),
                    ), correlation_id="full-process",
                )
                assert (await handle.wait()).return_code == 0
                await handle.close()
            settings.set_permission_profile("standard")
            with pytest.raises(PermissionError):
                await tools["read"].execute("downgraded-read", {"path": str(note)})
            with pytest.raises(PermissionError):
                await session.get_workspace_process_launcher().start(
                    ProcessLaunchRequest(
                        command=("never-start",), cwd=str(outside), effective_environment=(),
                    ), correlation_id="downgraded-process",
                )
            with pytest.raises(PermissionError):
                await session.execute_bash("echo rejected", cwd=str(outside))
            await session.execute_bash("echo standard")
            assert session.get_exec_service().execution_profile.readable_roots == (workspace,)
        finally:
            await session.dispose()

    asyncio.run(scenario())


def test_full_keeps_required_workspace_containment_at_bootstrap(tmp_path: Path, monkeypatch) -> None:
    import loushang.coding.composition.bootstrap as bootstrap
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.sandbox import SandboxSettings

    original_bind = bootstrap.bind_coding_sandbox_runtime
    bindings = []

    def bind_with_test_backend(**kwargs):
        # Keep this a Product admission test, independent of installed OS
        # backends. Required backend availability is covered by Harness tests.
        bindings.append(kwargs)
        return original_bind(**{**kwargs, "settings": SandboxSettings()})

    monkeypatch.setattr(
        bootstrap, "bind_coding_sandbox_runtime", bind_with_test_backend
    )

    async def scenario() -> None:
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        outside = tmp_path / "outside.txt"
        outside.write_text("private", encoding="utf-8")
        settings = SettingsManager(ControlConfig(sandbox=SandboxSettings(enabled=True, requirement="required")))
        settings.set_permission_profile("full_access")
        manager = await SessionManager.new(session_dir=tmp_path / "sessions", cwd=workspace, persist=False)
        session = bootstrap.create_agent_session(
            session_manager=manager, model=_model(),
            services=bootstrap.create_services(settings_manager=settings),
        )
        try:
            assert bindings[0]["settings"].requirement == "required"
            assert bindings[0]["execution_profile"].readable_roots == (workspace,)
            await session.prepare_model_call_runtime()
            tool = next(tool for tool in session.agent.tools if tool.name == "read")
            with pytest.raises(PermissionError):
                await tool.execute("required-outside", {"path": str(outside)})
        finally:
            await session.dispose()

    asyncio.run(scenario())


def test_create_agent_session_projects_default_lsp_environment(tmp_path) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.lsp import INSPECT_SYMBOL_TOOL_NAME, LspServerDefinition
    from loushang.coding.session.manager import SessionManager

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )

    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        lsp_definitions=(
            LspServerDefinition(
                id="python-test",
                command=("python-language-server", "--stdio"),
                language_extensions={"python": (".py",)},
            ),
        ),
    )

    asyncio.run(session.set_active_tools([INSPECT_SYMBOL_TOOL_NAME]))
    assert INSPECT_SYMBOL_TOOL_NAME in {
        definition.name for definition in session.get_all_tools()
    }
    asyncio.run(session.dispose())


def test_on_demand_lsp_discovers_installed_product_defaults(
    tmp_path,
    monkeypatch,
) -> None:
    from functools import partial

    import loushang.coding.composition.bootstrap as coding_bootstrap
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.lsp import LspServerDefinition
    from loushang.coding.lsp.discovery import discover_lsp_catalog
    from loushang.coding.session.manager import SessionManager

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "loushang-home"))
    executable_dir = tmp_path / "bin"
    executable_dir.mkdir()
    executable = executable_dir / "pyright-langserver"
    executable.write_text("#!/bin/sh\n", encoding="utf-8")
    executable.chmod(0o755)
    project = tmp_path / "project"
    project.mkdir()
    captured_definitions: list[LspServerDefinition] = []
    bind_discovery = coding_bootstrap.bind_coding_lsp_discovery

    def capture_definitions(**kwargs):
        catalog = discover_lsp_catalog(**kwargs)
        captured_definitions.extend(catalog.definitions)
        return catalog

    monkeypatch.setattr(
        coding_bootstrap,
        "bind_coding_lsp_discovery",
        partial(bind_discovery, discover=capture_definitions),
    )
    services = create_services(
        settings_manager=SettingsManager(
            ControlConfig(capabilities={"coding.lsp": "on_demand"}),
            global_settings_path=tmp_path / "config" / "settings.json",
            project_settings_path=project / ".loushang" / "settings.json",
        )
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(project),
            persist=False,
        )
    )

    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        services=services,
        lsp_baseline_environment={"PATH": str(executable_dir)},
    )

    assert captured_definitions == []
    asyncio.run(session.set_active_tools(["inspect_symbol"]))
    assert [definition.id for definition in captured_definitions] == ["pyright"]
    assert captured_definitions[0].command == (str(executable.resolve()), "--stdio")
    asyncio.run(session.dispose())


@pytest.mark.parametrize(
    ("capability_mode", "no_tools"),
    [("disabled", None), ("always", "all")],
)
def test_disabled_lsp_session_does_not_resolve_the_default_plugin(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capability_mode: Literal["disabled", "always"],
    no_tools: Literal["all"] | None,
) -> None:
    from loushang.coding.composition import capability_plugins
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager

    def reject_plugin_resolution(*_args, **_kwargs):
        raise AssertionError("disabled LSP must not resolve or import its Plugin")

    monkeypatch.setattr(
        capability_plugins,
        "_MANAGED_CAPABILITY_COMPILER",
        reject_plugin_resolution,
    )
    project = tmp_path / "project"
    project.mkdir()
    session = create_agent_session(
        session_manager=asyncio.run(
            SessionManager.new(
                session_dir=tmp_path / "sessions",
                cwd=str(project),
                persist=False,
            )
        ),
        model=_model(),
        services=create_services(
            settings_manager=SettingsManager(
                ControlConfig(capabilities={"coding.lsp": capability_mode})
            )
        ),
        no_tools=no_tools,
    )

    assert session.get_lsp_status().enabled is False
    assert {"document_outline", "inspect_symbol"}.isdisjoint(
        definition.name for definition in session.get_all_tools()
    )
    asyncio.run(session.dispose())


@pytest.mark.usefixtures("legacy_coding_route")
def test_lsp_preparation_failure_closes_the_prepared_base_revision(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import loushang.coding.composition.bootstrap as coding_bootstrap
    from loushang.coding.composition import capability_plugins
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager

    prepared = []
    with plugin_startup_runtime._PROCESS_STARTUP_LEASES_LOCK:
        original_lease_count = len(plugin_startup_runtime._PROCESS_STARTUP_LEASES)
    prepare_base = coding_bootstrap.prepare_managed_coding_base_plugin_assembly

    def capture_base(*args, **kwargs):
        assembly = prepare_base(*args, **kwargs)
        prepared.append(assembly)
        return assembly

    def reject_lsp(*_args, **_kwargs):
        raise RuntimeError("injected LSP preparation failure")

    monkeypatch.setattr(
        coding_bootstrap,
        "prepare_managed_coding_base_plugin_assembly",
        capture_base,
    )
    monkeypatch.setattr(
        capability_plugins,
        "_MANAGED_CAPABILITY_COMPILER",
        reject_lsp,
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )

    with pytest.raises(RuntimeError, match="injected LSP preparation failure"):
        create_agent_session(
            session_manager=manager,
            model=_model(),
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "always"})
                )
            ),
        )

    assert len(prepared) == 1
    assert prepared[0].package.revision_handle.closed is True
    lifecycle = prepared[0].management_lease.lifecycle
    startup_lease_path = _coding_owner_generations._MEMBERSHIP_POLICY.startup_path(
        lifecycle.layout,
        startup_id=lifecycle.startup_id,
    )
    assert lifecycle.layout.root.exists() is False
    with plugin_startup_runtime._PROCESS_STARTUP_LEASES_LOCK:
        assert startup_lease_path not in (
            plugin_startup_runtime._PROCESS_STARTUP_LEASES
        )
        assert (
            len(plugin_startup_runtime._PROCESS_STARTUP_LEASES) == original_lease_count
        )


@pytest.mark.usefixtures("legacy_coding_route")
def test_base_assembly_failure_releases_ephemeral_startup_lease_and_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import loushang.coding.composition.bootstrap as coding_bootstrap
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager

    captured_lifecycles = []
    with plugin_startup_runtime._PROCESS_STARTUP_LEASES_LOCK:
        original_lease_count = len(plugin_startup_runtime._PROCESS_STARTUP_LEASES)

    def reject_base_assembly(*_args, **kwargs):
        lifecycle = kwargs["lifecycle"]
        captured_lifecycles.append(lifecycle)
        startup_lease_path = _coding_owner_generations._MEMBERSHIP_POLICY.startup_path(
            lifecycle.layout,
            startup_id=lifecycle.startup_id,
        )
        with plugin_startup_runtime._PROCESS_STARTUP_LEASES_LOCK:
            assert startup_lease_path in (
                plugin_startup_runtime._PROCESS_STARTUP_LEASES
            )
        raise RuntimeError("injected base assembly failure")

    monkeypatch.setattr(
        coding_bootstrap,
        "prepare_managed_coding_base_plugin_assembly",
        reject_base_assembly,
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )

    with pytest.raises(RuntimeError, match="injected base assembly failure"):
        create_agent_session(
            session_manager=manager,
            model=_model(),
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "disabled"})
                )
            ),
        )

    [lifecycle] = captured_lifecycles
    startup_lease_path = _coding_owner_generations._MEMBERSHIP_POLICY.startup_path(
        lifecycle.layout,
        startup_id=lifecycle.startup_id,
    )
    assert lifecycle.layout.root.exists() is False
    with plugin_startup_runtime._PROCESS_STARTUP_LEASES_LOCK:
        assert startup_lease_path not in (
            plugin_startup_runtime._PROCESS_STARTUP_LEASES
        )
        assert (
            len(plugin_startup_runtime._PROCESS_STARTUP_LEASES) == original_lease_count
        )


@pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="Linux pre-fence owner"
)
def test_default_base_materializer_is_not_constructed_after_package_fence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import loushang.coding.composition.bootstrap as coding_bootstrap
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_package_epoch_layout,
    )
    from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
        PackageEpochFenceJournal,
        PackageEpochFenceRequestV1,
    )
    from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
        PackagePosixEpochCutoverError,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = _coding_package_layout.resolve_coding_plugin_lifecycle_state_layout(
        workspace
    )
    lifecycle = _coding_lifecycle.build_coding_plugin_lifecycle(layout)
    lifecycle.release_owned_process_startup_lease()
    epoch = resolve_coding_package_epoch_layout(layout)
    PackageEpochFenceJournal(epoch.control_root / "epoch.jsonl").publish(
        PackageEpochFenceRequestV1.create(
            store_id=epoch.store_id,
            prior_fence=None,
            legacy_root_identity="a" * 64,
            fenced_root_identity="b" * 64,
            namespace_id="c" * 64,
            minimum_runtime_version="2.0.0",
            minimum_runtime_protocol_epoch=2,
            quiescence_receipt_id="d" * 64,
            snapshot_receipt_id="e" * 64,
            root_switch_receipt_id="f" * 64,
        )
    )
    default_base_materializers: list[Path] = []
    original_materializer = coding_bootstrap.PackageMaterializer

    def materializer_spy(**kwargs):
        if Path(kwargs["install_root"]) == layout.package_install_root:
            default_base_materializers.append(Path(kwargs["install_root"]))
        return original_materializer(**kwargs)

    monkeypatch.setattr(coding_bootstrap, "PackageMaterializer", materializer_spy)
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(workspace),
            persist=True,
        )
    )
    with pytest.raises(PackagePosixEpochCutoverError) as refused:
        create_agent_session(
            session_manager=manager,
            model=_model(),
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "disabled"})
                )
            ),
        )
    assert refused.value.code == "package_epoch_cutover_identity_changed"
    assert default_base_materializers == []


@pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="Linux Product runtime owner"
)
def test_standalone_runtime_fenced_default_refuses_without_legacy_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import loushang.coding.package.product_runtime as product_runtime
    from loushang.coding.composition.bootstrap import (
        create_agent_session_runtime,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_package_epoch_layout,
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
        PackageEpochFenceError,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    epoch = resolve_coding_package_epoch_layout(layout)
    epoch.control_root.mkdir(parents=True, mode=0o700)
    (epoch.control_root / "epoch.jsonl").write_text("invalid B fence\n")
    selected: list[str] = []

    def refuse_product(*_args: object, **_kwargs: object) -> None:
        selected.append("product")
        raise ValueError("invalid B fence")

    def reject_legacy(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("fenced standalone startup reached legacy materializer")

    monkeypatch.setattr(
        product_runtime, "open_coding_fenced_product_application_owner", refuse_product
    )
    monkeypatch.setattr(
        "loushang.harness.session.bootstrap_construction.resolve_session_package_install_root", reject_legacy
    )

    async def scenario() -> None:
        runtime = create_agent_session_runtime(
            session_dir=tmp_path / "sessions",
            model=_model(),
            services=create_services(settings_manager=SettingsManager(ControlConfig())),
            persist=False,
        )
        try:
            with pytest.raises(PackageEpochFenceError, match="cannot be decoded"):
                await runtime.create_session(cwd=str(workspace))
            assert selected == []
        finally:
            await runtime.dispose_session_runtime()

    asyncio.run(scenario())


@pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="Linux Product runtime owner"
)
def test_direct_session_fenced_default_refuses_without_legacy_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import loushang.coding.package.product_runtime as product_runtime
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_package_epoch_layout,
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
        PackageEpochFenceError,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    epoch = resolve_coding_package_epoch_layout(layout)
    epoch.control_root.mkdir(parents=True, mode=0o700)
    (epoch.control_root / "epoch.jsonl").write_text("invalid B fence\n")
    selected: list[str] = []

    def refuse_product(*_args: object, **_kwargs: object) -> None:
        selected.append("product")
        raise ValueError("invalid B fence")

    def reject_legacy(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("fenced direct startup reached legacy materializer")

    monkeypatch.setattr(
        product_runtime, "open_coding_fenced_product_application_owner", refuse_product
    )
    monkeypatch.setattr(
        "loushang.harness.session.bootstrap_construction.resolve_session_package_install_root", reject_legacy
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(workspace), persist=False
        )
    )
    with pytest.raises(PackageEpochFenceError, match="cannot be decoded"):
        create_agent_session(session_manager=manager, model=_model())
    assert selected == []


def test_catalog_default_publishes_base_tools_and_commands_as_owner_generations(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

    assembly_counts = _count_final_product_assembly(monkeypatch)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "captured.txt").write_text(
        "filesystem-captured",
        encoding="utf-8",
    )

    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(workspace),
            persist=False,
        )
        registry = WorkspaceToolRegistry()
        assert registry.list_definitions() == []
        session = create_agent_session(
            session_manager=manager,
            model=_model(),
            tool_registry=registry,
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "disabled"})
                )
            ),
        )
        # Selection may be reused from the local package route; base
        # compilation still happens exactly once with LSP disabled.
        assert assembly_counts["selection"] in {0, 1}
        assert assembly_counts["compilation"] == 1
        assert session._tool_exec_service is None
        assert session._composition.tool_controller.tool_registry is registry
        inputs = session._capability_composition_inputs
        assert inputs is not None
        assert inputs.component_requests == ()
        assert {
            (item.plugin_id, item.contribution_id)
            for item in inputs.product_composition.catalog_admissions
        } == {
            ("coding.base", "coding.builtin"),
            ("coding.base", "coding.standard"),
        }
        assert {item.name for item in session.get_all_tools()}.isdisjoint(
            {"bash", "edit", "find", "grep", "ls", "read", "write"}
        )
        assert "session" not in {item.name for item in session.list_commands()}

        await session.prepare_model_call_runtime()

        assert {"bash", "edit", "find", "grep", "ls", "read", "write"}.issubset(
            {item.name for item in session.get_all_tools()}
        )
        assert "session" in {item.name for item in session.list_commands()}
        assert len(session._capability_owner_generations) == 2
        assert await session.execute_command_async("session", "") is not None
        command_registrations = tuple(
            item
            for item in session.get_effective_runtime_view().registrations
            if item.surface == "session_command_pack"
        )
        assert len(command_registrations) == 1
        assert command_registrations[0].public_key == "harness.session.standard"
        assert command_registrations[0].owner_id == "commands.session"
        assert command_registrations[0].attachment == "effective"

        tools_selection = await session.execute_command_async(
            "tools",
            "only read bash",
        )
        assert isinstance(tools_selection.result, dict)
        assert tools_selection.result["status"] == "ok"
        assert set(session.get_active_tool_names()) == {"bash", "read"}
        tools = {tool.name: tool for tool in session.agent.tools}
        read_tool = tools["read"]
        bash_tool = tools["bash"]
        read_result = await read_tool.execute(
            "catalog-captured-read",
            {"path": "captured.txt"},
        )
        assert read_result.content[0].text == "filesystem-captured"
        bash_result = await bash_tool.execute(
            "catalog-captured-bash",
            {"command": "printf process-captured"},
        )
        assert "process-captured" in bash_result.content[0].text

        await session.dispose()
        assert {item.name for item in registry.list_definitions()}.isdisjoint(
            {"bash", "edit", "find", "grep", "ls", "read", "write"}
        )
        with pytest.raises(RuntimeError):
            await bash_tool.execute(
                "disposed-catalog-bash",
                {"command": "printf should-not-run"},
            )
        with pytest.raises(RuntimeError):
            await read_tool.execute(
                "disposed-catalog-read",
                {"path": "captured.txt"},
            )

    asyncio.run(scenario())


def test_windows_catalog_session_prompt_matches_selected_shell_tool(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager
    from loushang.foundation.host_environment import (
    HostEnvironment,
    LocalHostEnvironmentProbe,
)

    monkeypatch.setattr(
        LocalHostEnvironmentProbe,
        "detect",
        lambda _self: HostEnvironment("windows", "win32", "amd64"),
    )

    async def scenario() -> None:
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(workspace),
            persist=False,
        )
        session = create_agent_session(
            session_manager=manager,
            model=_model(),
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "disabled"})
                )
            ),
            enable_multiagent=True,
        )
        try:
            await session.prepare_model_call_runtime()
            tool_names = {item.name for item in session.get_all_tools()}
            assert "shell" in tool_names
            assert "bash" not in tool_names
            assert "bash" not in session.agent.system_prompt
            assert "command or shell Tool" in session.agent.system_prompt
            assert "tools: shell, read, grep, find, ls" in session.agent.system_prompt
        finally:
            await session.dispose()

    asyncio.run(scenario())


def test_base_tool_midstage_failure_leaves_no_visible_or_owned_generation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.prompt import CODING_STANDARD_SYSTEM_PROMPT_FRAGMENT
    from loushang.coding.session.manager import SessionManager

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        services=create_services(
            settings_manager=SettingsManager(
                ControlConfig(capabilities={"coding.lsp": "disabled"})
            )
        ),
    )
    controller = session._composition.tool_controller
    registry = controller.tool_registry
    command_registry = session._command_generation_registry
    assert registry is not None
    assert command_registry is not None
    initial_bundle = session.resource_bundle
    initial_prompt = session.agent.system_prompt
    initial_prompt_descriptors = tuple(initial_bundle.prompts)
    initial_skills = tuple(initial_bundle.skills)
    assert any(item.name == "standard" for item in initial_prompt_descriptors)
    assert any(item.name == "standard" for item in initial_skills)
    assert CODING_STANDARD_SYSTEM_PROMPT_FRAGMENT.rstrip() in initial_prompt
    assert session._resource_catalog_snapshot is None
    assert session._resource_catalog_projection is None
    assert session._skill_catalog_consumer is None
    original_stage = controller.stage_runtime_tool

    def fail_midstage(tool, **kwargs):  # type: ignore[no-untyped-def]
        if getattr(tool, "name", None) == "grep":
            raise RuntimeError("injected base Tool staging failure")
        return original_stage(tool, **kwargs)

    monkeypatch.setattr(controller, "stage_runtime_tool", fail_midstage)
    with pytest.raises(RuntimeError, match="base Tool staging failure"):
        asyncio.run(session.prepare_model_call_runtime())

    assert session._capability_owner_generations == ()
    assert session._resource_catalog_snapshot is None
    assert session._resource_catalog_projection is None
    assert session._skill_catalog_consumer is None
    assert session.resource_bundle is initial_bundle
    assert tuple(session.resource_bundle.prompts) == initial_prompt_descriptors
    assert tuple(session.resource_bundle.skills) == initial_skills
    assert session.agent.system_prompt == initial_prompt
    assert registry.registration_inventory == ()
    assert command_registry.registration_inventory == ()
    assert {item.name for item in registry.list_definitions()}.isdisjoint(
        {"bash", "edit", "find", "grep", "ls", "read", "write"}
    )
    asyncio.run(session.dispose())


def test_base_command_failure_rolls_back_staged_tools_and_clears_inventory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.prompt import CODING_STANDARD_SYSTEM_PROMPT_FRAGMENT
    from loushang.coding.session.manager import SessionManager

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        services=create_services(
            settings_manager=SettingsManager(
                ControlConfig(capabilities={"coding.lsp": "disabled"})
            )
        ),
    )
    registry = session._composition.tool_controller.tool_registry
    command_registry = session._command_generation_registry
    assert registry is not None
    assert command_registry is not None
    initial_bundle = session.resource_bundle
    initial_prompt = session.agent.system_prompt
    initial_prompt_descriptors = tuple(initial_bundle.prompts)
    initial_skills = tuple(initial_bundle.skills)
    assert any(item.name == "standard" for item in initial_prompt_descriptors)
    assert any(item.name == "standard" for item in initial_skills)
    assert CODING_STANDARD_SYSTEM_PROMPT_FRAGMENT.rstrip() in initial_prompt
    assert session._resource_catalog_snapshot is None
    assert session._resource_catalog_projection is None
    assert session._skill_catalog_consumer is None

    def fail_command(*_args, **_kwargs):  # type: ignore[no-untyped-def]
        raise RuntimeError("injected base Command staging failure")

    monkeypatch.setattr(command_registry, "stage_pack", fail_command)
    with pytest.raises(RuntimeError, match="base Command staging failure"):
        asyncio.run(session.prepare_model_call_runtime())

    assert session._capability_owner_generations == ()
    assert session._resource_catalog_snapshot is None
    assert session._resource_catalog_projection is None
    assert session._skill_catalog_consumer is None
    assert session.resource_bundle is initial_bundle
    assert tuple(session.resource_bundle.prompts) == initial_prompt_descriptors
    assert tuple(session.resource_bundle.skills) == initial_skills
    assert session.agent.system_prompt == initial_prompt
    assert registry.registration_inventory == ()
    assert command_registry.registration_inventory == ()
    assert {item.name for item in registry.list_definitions()}.isdisjoint(
        {"bash", "edit", "find", "grep", "ls", "read", "write"}
    )
    asyncio.run(session.dispose())


def test_base_owner_commit_failure_restores_catalog_and_every_owner_generation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.runtime.registration import RegistrationScope

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        services=create_services(
            settings_manager=SettingsManager(
                ControlConfig(capabilities={"coding.lsp": "disabled"})
            )
        ),
    )
    registry = session._composition.tool_controller.tool_registry
    command_registry = session._command_generation_registry
    bootstrap = session._initial_resource_catalog_bootstrap
    initial_bundle = session.resource_bundle
    assert registry is not None
    assert command_registry is not None
    assert bootstrap is not None
    assert session._resource_catalog_snapshot is None
    assert session._resource_catalog_projection is None

    original_commit = RegistrationScope.commit
    committed_owners: list[str] = []

    def fail_second_commit(scope: RegistrationScope) -> None:
        original_commit(scope)
        if scope.owner.owner_id not in {"tools.workspace", "commands.session"}:
            return
        committed_owners.append(scope.owner.owner_id)
        if len(committed_owners) == 2:
            raise RuntimeError("injected second base owner commit failure")

    monkeypatch.setattr(RegistrationScope, "commit", fail_second_commit)

    with pytest.raises(RuntimeError, match="second base owner commit failure"):
        asyncio.run(session.prepare_model_call_runtime())

    assert set(committed_owners) == {"tools.workspace", "commands.session"}
    assert session._capability_owner_generations == ()
    assert session.resource_bundle is initial_bundle
    assert session._resource_catalog_snapshot is None
    assert session._resource_catalog_projection is None
    assert registry.registration_inventory == ()
    assert command_registry.registration_inventory == ()
    assert {item.name for item in session.get_all_tools()}.isdisjoint(
        {"bash", "edit", "find", "grep", "ls", "read", "write"}
    )
    with pytest.raises(RuntimeError, match="Resources Capability is not mounted"):
        session.list_commands()
    assert bootstrap.state == "disposed"
    assert session._capability_graph_runtime.is_closed is True

    asyncio.run(session.dispose())


def test_lsp_and_base_publish_three_owner_generations_from_product_compilation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.lsp import LspServerDefinition
    from loushang.coding.session.manager import SessionManager

    assembly_counts = _count_final_product_assembly(monkeypatch)
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        services=create_services(
            settings_manager=SettingsManager(
                ControlConfig(capabilities={"coding.lsp": "always"})
            )
        ),
        lsp_definitions=(
            LspServerDefinition(
                id="python-test",
                command=("python-language-server", "--stdio"),
                language_extensions={"python": (".py",)},
            ),
        ),
    )
    assert assembly_counts["selection"] == 1
    assert assembly_counts["compilation"] in {1, 2}
    initial_assembly_counts = assembly_counts.copy()
    lsp_assembly = session._coding_lsp_plugin_assembly
    inputs = session._capability_composition_inputs
    assert lsp_assembly is not None
    assert inputs is not None
    assert (
        inputs.product_composition is lsp_assembly.plugin_assembly.product_composition
    )
    assert lsp_assembly.selection.plan.selected_plugin_ids == (
        "coding.base",
        "coding.lsp.default",
    )
    assert {
        (item.plugin_id, item.contribution_id)
        for item in inputs.product_composition.catalog_admissions
    } == {
        ("coding.base", "coding.builtin"),
        ("coding.base", "coding.standard"),
        ("coding.lsp.default", "coding-lsp-tools"),
    }

    asyncio.run(session.prepare_model_call_runtime())
    assert assembly_counts == initial_assembly_counts
    assert len(session._capability_owner_generations) == 3
    asyncio.run(session.dispose())


def test_default_lsp_plugin_rejects_the_legacy_reader_side_door(
    tmp_path: Path,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.session.manager import SessionManager

    project = tmp_path / "project"
    project.mkdir()
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(project),
            persist=False,
        )
    )

    with pytest.raises(ValueError, match="only through harness.workspace"):
        create_agent_session(
            session_manager=manager,
            model=_model(),
            lsp_read_text=lambda _path: "legacy side door",
        )


@pytest.mark.parametrize(
    "force_portable_revision_io",
    (False, True),
    ids=("descriptor", "portable"),
)
def test_default_lsp_plugin_mounts_through_session_graph_and_retires(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    force_portable_revision_io: bool,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.lsp import (
        DOCUMENT_OUTLINE_TOOL_NAME,
        INSPECT_SYMBOL_TOOL_NAME,
        LspServerDefinition,
    )
    from loushang.coding.session.manager import SessionManager

    if force_portable_revision_io:
        import loushang.harness.resources.plugins.revisions as revisions_module

        monkeypatch.setattr(
            revisions_module,
            "_supports_descriptor_relative_revision_io",
            lambda: False,
        )

    async def scenario() -> None:
        project = tmp_path / "project"
        project.mkdir()
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(project),
            persist=False,
        )
        session = create_agent_session(
            session_manager=manager,
            model=_model(),
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "always"})
                )
            ),
            lsp_definitions=(
                LspServerDefinition(
                    id="python-test",
                    command=("python-language-server", "--stdio"),
                    language_extensions={"python": (".py",)},
                ),
            ),
            lsp_baseline_environment={"PATH": "/admitted/bin"},
        )
        tool_names = {DOCUMENT_OUTLINE_TOOL_NAME, INSPECT_SYMBOL_TOOL_NAME}
        registry = session._composition.tool_controller.tool_registry
        assert registry is not None
        assert tool_names.isdisjoint(
            definition.name for definition in registry.list_definitions()
        )
        assert session.get_lsp_status().enabled is False
        assert session._coding_lsp_plugin_assembly is not None
        plugin_state_root = session._coding_lsp_plugin_assembly.state_root
        assert plugin_state_root.is_dir()

        await session.prepare_model_call_runtime()

        snapshot = session._capability_graph_runtime.snapshot
        assert snapshot is not None
        assert "coding.lsp" in {node.capability_id for node in snapshot.nodes}
        assert tool_names <= set(session.get_active_tool_names())
        assert session.get_lsp_status().enabled is True
        assert session._coding_lsp_plugin_assembly is not None
        assert session._coding_lsp_plugin_assembly._closed is True
        assert not plugin_state_root.exists()
        assert not (tmp_path / "sessions").exists()

        await session.dispose()

        assert tool_names.isdisjoint(
            definition.name for definition in registry.list_definitions()
        )

    asyncio.run(scenario())


def test_default_lsp_plugin_rolls_back_graph_when_tool_staging_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.lsp import (
        DOCUMENT_OUTLINE_TOOL_NAME,
        INSPECT_SYMBOL_TOOL_NAME,
        LspServerDefinition,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.session.tool_controller import SessionToolController

    stage_runtime_tool = SessionToolController.stage_runtime_tool

    def fail_second_tool(self, tool, **kwargs):
        if getattr(tool, "name", None) == INSPECT_SYMBOL_TOOL_NAME:
            raise RuntimeError("injected plugin Tool staging failure")
        return stage_runtime_tool(self, tool, **kwargs)

    monkeypatch.setattr(
        SessionToolController,
        "stage_runtime_tool",
        fail_second_tool,
    )

    async def scenario() -> None:
        project = tmp_path / "project"
        project.mkdir()
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(project),
            persist=False,
        )
        session = create_agent_session(
            session_manager=manager,
            model=_model(),
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "always"})
                )
            ),
            lsp_definitions=(
                LspServerDefinition(
                    id="python-test",
                    command=("python-language-server", "--stdio"),
                    language_extensions={"python": (".py",)},
                ),
            ),
        )
        registry = session._composition.tool_controller.tool_registry
        assert registry is not None

        with pytest.raises(
            RuntimeError,
            match="injected plugin Tool staging failure",
        ):
            await session.prepare_model_call_runtime()

        assert {DOCUMENT_OUTLINE_TOOL_NAME, INSPECT_SYMBOL_TOOL_NAME}.isdisjoint(
            definition.name for definition in registry.list_definitions()
        )
        assert session._capability_graph_runtime.is_closed is True
        assert session.get_lsp_status().enabled is False
        assert session._coding_lsp_plugin_assembly is not None
        assert session._coding_lsp_plugin_assembly._closed is True
        await session.dispose()

    asyncio.run(scenario())


def test_create_agent_session_result_returns_sdk_creation_snapshot(tmp_path) -> None:
    from loushang.coding import CreateAgentSessionResult, create_agent_session_result
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.session.manager import SessionManager

    project_root = tmp_path / "project"
    project_root.mkdir()
    services = create_services()
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_root), persist=False
        )
    )
    services.diagnostics_service.capture_failure(
        code="sdk_snapshot_warning",
        error="snapshot",
        phase="startup",
        source="bootstrap",
        level="warning",
        session_id=manager.get_header().conversation_id,
    )

    result = create_agent_session_result(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    assert isinstance(result, CreateAgentSessionResult)
    assert result.session.session_manager is manager
    assert result.resource_bundle is result.session.resource_bundle
    assert result.cwd_bound_services_audit is result.session.cwd_bound_services_audit
    assert [
        record.code
        for record in result.diagnostics
        if record.phase == "startup" and record.type != "info"
    ] == ["sdk_snapshot_warning"]

    services.diagnostics_service.capture_failure(
        code="later_warning",
        error="later",
        phase="startup",
        source="bootstrap",
        level="warning",
        session_id=result.session.session_id,
    )

    assert [
        record.code
        for record in result.diagnostics
        if record.phase == "startup" and record.type != "info"
    ] == ["sdk_snapshot_warning"]


def test_create_agent_session_services_builds_cwd_bound_services(tmp_path) -> None:
    from loushang.coding import AgentSessionServices, create_agent_session_services

    project_root = tmp_path / "project"
    settings_dir = project_root / ".loushang"
    settings_dir.mkdir(parents=True)
    (project_root / "AGENTS.md").write_text("Project guidance", encoding="utf-8")
    (settings_dir / "settings.json").write_text(
        '{"system_prompt": "Project prompt."}',
        encoding="utf-8",
    )

    services = create_agent_session_services(
        cwd=project_root,
        global_settings_path=tmp_path / "global" / "settings.json",
    )

    assert isinstance(services, AgentSessionServices)
    assert services.cwd == str(project_root.resolve())
    assert services.settings_manager.get_settings().system_prompt == "Project prompt."
    assert services.resource_bundle is not None
    assert services.resource_bundle.agents_md == "Project guidance"
    assert services.diagnostics == ()


def test_create_agent_session_from_services_uses_cwd_bound_services(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from loushang.coding import (
        create_agent_session_from_services,
        create_agent_session_services,
    )
    from loushang.coding.session.manager import SessionManager

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    project_root = tmp_path / "project"
    project_root.mkdir()
    agent_services = create_agent_session_services(
        cwd=project_root,
        global_settings_path=tmp_path / "global" / "settings.json",
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_root), persist=False
        )
    )

    result = create_agent_session_from_services(
        agent_services=agent_services,
        session_manager=manager,
        model=_model(),
    )

    assert result.session.settings_manager is agent_services.settings_manager
    assert result.session.resource_loader is not agent_services.resource_loader
    asyncio.run(result.session.prepare_model_call_runtime())
    assert result.session.resource_loader.get_resource_bundle().cwd == Path(
        agent_services.cwd
    )
    assert result.session.session_manager is manager


def test_create_agent_session_services_loads_extension_flags_and_values(
    standalone_workspace,
) -> None:
    from loushang.coding import create_agent_session_services

    project_root = standalone_workspace / "project"
    extensions_dir = project_root / "extensions"
    extensions_dir.mkdir(parents=True)
    (extensions_dir / "flags.py").write_text(
        "\n".join(
            [
                "def register(api):",
                "    api.register_flag('plan', type='boolean', default=False)",
                "    api.register_flag('request-id', type='string')",
            ]
        ),
        encoding="utf-8",
    )

    agent_services = create_agent_session_services(
        cwd=project_root,
        global_settings_path=standalone_workspace / "global" / "settings.json",
        extension_flag_values={"plan": True, "request-id": "req-123"},
    )

    assert agent_services.extension_runner is not None
    assert [flag.name for flag in agent_services.extension_runner.get_flags()] == [
        "plan",
        "request-id",
    ]
    assert agent_services.extension_runner.get_flag_values() == {
        "plan": True,
        "request-id": "req-123",
    }
    assert agent_services.diagnostics == ()


def test_create_agent_session_from_services_applies_extension_flag_values(
    standalone_workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from loushang.coding import (
        create_agent_session_from_services,
        create_agent_session_services,
    )
    from loushang.coding.session.manager import SessionManager

    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "home"))
    project_root = standalone_workspace / "project"
    extensions_dir = project_root / "extensions"
    extensions_dir.mkdir(parents=True)
    (extensions_dir / "flags.py").write_text(
        "\n".join(
            [
                "def register(api):",
                "    api.register_flag('plan', type='boolean', default=False)",
                "    api.register_flag('request-id', type='string')",
            ]
        ),
        encoding="utf-8",
    )
    agent_services = create_agent_session_services(
        cwd=project_root,
        global_settings_path=standalone_workspace / "global" / "settings.json",
        extension_flag_values={"plan": True, "request-id": "req-123"},
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=standalone_workspace / "sessions",
            cwd=str(project_root),
            persist=False,
        )
    )

    result = create_agent_session_from_services(
        agent_services=agent_services,
        session_manager=manager,
        model=_model(),
    )

    assert result.session.extension_runner.get_flag_values() == {
        "plan": True,
        "request-id": "req-123",
    }


def test_create_agent_session_services_reports_extension_flag_value_errors(
    standalone_workspace,
) -> None:
    from loushang.coding import create_agent_session_services

    project_root = standalone_workspace / "project"
    extensions_dir = project_root / "extensions"
    extensions_dir.mkdir(parents=True)
    (extensions_dir / "flags.py").write_text(
        "\n".join(
            [
                "def register(api):",
                "    api.register_flag('request-id', type='string')",
            ]
        ),
        encoding="utf-8",
    )

    agent_services = create_agent_session_services(
        cwd=project_root,
        global_settings_path=standalone_workspace / "global" / "settings.json",
        extension_flag_values={"unknown": True, "request-id": True},
    )

    assert [record.code for record in agent_services.diagnostics] == [
        "unknown_extension_flag",
        "extension_flag_value_required",
    ]
    assert agent_services.extension_runner is not None
    assert agent_services.extension_runner.get_flag_values() == {}


def test_audit_cwd_bound_services_reports_project_settings_mismatch(tmp_path) -> None:
    from loushang.coding import create_agent_session_result, create_services
    from loushang.coding.control import SettingsManager
    from loushang.coding.control.settings_store import default_project_settings_path
    from loushang.coding.session.manager import SessionManager

    project_a = tmp_path / "project-a"
    project_b = tmp_path / "project-b"
    project_a.mkdir()
    project_b.mkdir()
    settings_manager = SettingsManager(
        project_settings_path=default_project_settings_path(project_a)
    )
    services = create_services(settings_manager=settings_manager)
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_b), persist=False
        )
    )

    result = create_agent_session_result(
        session_manager=manager, services=services, model=_model(),
    )
    try:
        audit = result.cwd_bound_services_audit
        assert audit is not None
        assert any(record.code == "settings_project_cwd_mismatch" for record in result.diagnostics)
    finally:
        asyncio.run(result.session.dispose())

    assert audit.ok is False
    assert [issue.code for issue in audit.issues] == ["settings_project_cwd_mismatch"]
    assert audit.issues[0].details["project_root"] == str(project_a)
    assert audit.issues[0].details["session_cwd"] == str(project_b)


def test_audit_cwd_bound_services_accepts_matching_resource_bundle(tmp_path) -> None:
    from loushang.coding import create_agent_session_result, create_services
    from loushang.coding.session.manager import SessionManager

    project = tmp_path / "project"
    project.mkdir()
    services = create_services()
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project), persist=False
        )
    )

    result = create_agent_session_result(
        session_manager=manager, services=services, model=_model(),
    )
    try:
        audit = result.cwd_bound_services_audit
        assert audit is not None
        assert result.resource_bundle is not None
        assert result.resource_bundle.cwd == project
    finally:
        asyncio.run(result.session.dispose())

    assert audit.ok is True
    assert audit.issues == []


def test_create_agent_session_runtime_can_build_services_per_session_cwd(
    tmp_path,
) -> None:
    import asyncio

    from loushang.coding.composition.bootstrap import (
        create_agent_session_runtime,
        create_services,
    )

    project_a = tmp_path / "project-a"
    project_b = tmp_path / "project-b"
    project_a.mkdir()
    project_b.mkdir()
    created_cwds: list[str] = []

    def services_factory(cwd: str):
        created_cwds.append(cwd)
        return create_services()

    async def scenario() -> None:
        runtime = create_agent_session_runtime(
            session_dir=tmp_path / "sessions",
            model=_model(),
            services_factory=services_factory,
            persist=False,
        )

        first = await runtime.new_session(cwd=project_a)
        second = await runtime.new_session(cwd=project_b)

        assert created_cwds == [str(project_a.resolve()), str(project_b.resolve())]
        assert first.settings_manager is not second.settings_manager
        assert first.resource_loader is not second.resource_loader
        assert second.cwd_bound_services_audit.ok is True

    asyncio.run(scenario())


@pytest.fixture
def adaptive_reasoning_model() -> Model:
    model = _model()
    return replace(
        model,
        api="anthropic-messages",
        adapter=AnthropicMessagesConfig(thinking_mode="adaptive"),
        capabilities=replace(model.capabilities, reasoning_efforts=("low", "high")),
    )


def test_model_reasoning_preference_loads_on_fresh_startup(
    standalone_workspace: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.ai.model import ModelSelection
    from loushang.ai.provider.resolution import resolve_request_for_model
    from loushang.coding.composition.bootstrap import (
        create_agent_session_runtime,
        create_coding_workspace_services,
    )
    from loushang.harness.session.model_selection import (
        effective_reasoning_label,
        select_reasoning_level,
    )
    from loushang.harnesstui.selection.binding import select_session_model_preference

    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "home"))
    workspace = standalone_workspace / "workspace"
    workspace.mkdir(mode=0o700)
    selection = ModelSelection("kimi-code", "kimi-code-anthropic", "kimi-for-coding")
    query = f"{selection.provider}:{selection.endpoint_id}:{selection.model_id}"

    def services_factory(cwd: str):
        return create_coding_workspace_services(Path(cwd))

    async def scenario() -> None:
        for selected, next_label, next_effort in (
            ("high", "high", "high"),
            ("default", "default (max)", "max"),
        ):
            runtime = create_agent_session_runtime(
                session_dir=workspace / "sessions", model=selection, persist=False,
                services_factory=services_factory,
            )
            try:
                session = await runtime.create_session(cwd=workspace)
                outcome = await select_session_model_preference(session, query=f"{query} {selected}")
                assert outcome.startswith("Model set:") and "failed" not in outcome
                await select_reasoning_level(session, "low")
            finally:
                await runtime.dispose()

            restarted = create_agent_session_runtime(
                session_dir=workspace / "sessions", persist=False,
                services_factory=services_factory,
            )
            try:
                fresh = await restarted.create_session(cwd=workspace)
                assert fresh.get_model_selection() == selection
                assert effective_reasoning_label(fresh) == next_label
                request = resolve_request_for_model(
                    fresh.model, options=fresh.agent.get_effective_call_options(),
                    env={"KIMI_CODE_API_KEY": "offline-test-key"},
                )
                assert request.reasoning_effort == next_effort
            finally:
                await restarted.dispose()

    asyncio.run(scenario())


def test_new_session_keeps_explicit_reasoning_level(
    tmp_path: Path, adaptive_reasoning_model: Model,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session_runtime
    from loushang.harness.session.model_selection import (
        effective_reasoning_label,
        select_reasoning_level,
    )

    seen_efforts: list[str | None] = []

    async def stream_fn(model, context, options=None):
        reasoning = options.reasoning if options is not None else None
        seen_efforts.append(reasoning.effort if reasoning is not None else None)
        return _stream_with_final_message(_assistant_message("bootstrapped"))

    async def scenario() -> None:
        runtime = create_agent_session_runtime(
            session_dir=tmp_path,
            model=adaptive_reasoning_model,
            stream_fn=stream_fn,
            persist=False,
        )
        previous = await runtime.create_session(cwd=str(tmp_path))
        await select_reasoning_level(previous, "high")
        new = await runtime.new_session(cwd=str(tmp_path))

        assert new.thinking_level == "high"
        assert effective_reasoning_label(new) == "high"
        assert previous.session_manager.build_session_context().thinking_level == "high"
        assert new.session_manager.build_session_context().thinking_level == "high"
        await new.prompt("hi")
        assert seen_efforts == ["high"]
        await runtime.dispose()

    asyncio.run(scenario())


@pytest.mark.parametrize("reset", [False, True])
def test_new_session_keeps_startup_reasoning_unless_reset(
    tmp_path: Path, adaptive_reasoning_model: Model, reset: bool,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session_runtime
    from loushang.harness.session.model_selection import (
        effective_reasoning_label,
        select_reasoning_level,
    )

    async def scenario() -> None:
        runtime = create_agent_session_runtime(
            session_dir=tmp_path,
            model=adaptive_reasoning_model,
            thinking_level="high",
            persist=False,
        )
        previous = await runtime.create_session(cwd=str(tmp_path))
        assert previous.thinking_level == "high"
        if reset:
            await select_reasoning_level(previous, None)

        new = await runtime.new_session(cwd=str(tmp_path))
        reasoning = new.agent.get_effective_call_options().reasoning
        assert new.thinking_level == (None if reset else "high")
        assert effective_reasoning_label(new) == ("default" if reset else "high")
        assert (reasoning.effort if reasoning is not None else None) == new.thinking_level
        await runtime.dispose()

    asyncio.run(scenario())


def test_new_session_keeps_restored_reasoning_level(
    standalone_workspace: Path, adaptive_reasoning_model: Model, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.agent import synthetic_model_transport
    from loushang.coding.composition.bootstrap import create_agent_session_runtime

    @synthetic_model_transport
    async def stream_fn(model, context, options=None):
        return _stream_with_final_message(_assistant_message("bootstrapped"))

    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "home"))

    async def scenario() -> None:
        workspace = standalone_workspace / "workspace"
        workspace.mkdir(mode=0o700)
        session_dir = workspace / "sessions"
        original_runtime = create_agent_session_runtime(
            session_dir=session_dir, model=adaptive_reasoning_model, stream_fn=stream_fn,
        )
        original = await original_runtime.create_session(cwd=str(workspace))
        await original.set_thinking_level("high")
        await original.prompt("hi")
        path = original.session_manager.get_session_file()
        assert path is not None and path.is_file()
        await original_runtime.dispose()

        runtime = create_agent_session_runtime(
            session_dir=session_dir, model=adaptive_reasoning_model,
        )
        restored = await runtime.switch_session(path)
        assert restored is not original
        assert restored.thinking_level == "high"
        new = await runtime.new_session(cwd=str(workspace))
        reasoning = new.agent.get_effective_call_options().reasoning
        assert reasoning is not None and reasoning.effort == "high"
        await runtime.dispose()

    asyncio.run(scenario())


def test_new_session_skips_unsupported_reasoning_level(
    tmp_path: Path, adaptive_reasoning_model: Model,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session_runtime

    async def scenario() -> None:
        limited = replace(
            adaptive_reasoning_model,
            id="low-only",
            capabilities=replace(adaptive_reasoning_model.capabilities, reasoning_efforts=("low",)),
        )
        runtime = create_agent_session_runtime(
            session_dir=tmp_path,
            model=limited,
            thinking_level="low",
            persist=False,
        )
        previous = await runtime.create_session(cwd=str(tmp_path))
        await previous.set_model(adaptive_reasoning_model)
        await previous.set_thinking_level("high")
        new = await runtime.new_session(cwd=str(tmp_path))
        assert "high" not in new.get_available_thinking_levels()
        assert new.thinking_level == "low"
        await runtime.dispose()

    asyncio.run(scenario())


def test_new_session_uses_startup_reasoning_after_automatic_reset_on_another_model(
    tmp_path: Path, adaptive_reasoning_model: Model,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session_runtime

    async def scenario() -> None:
        limited = replace(
            adaptive_reasoning_model,
            id="low-only",
            capabilities=replace(adaptive_reasoning_model.capabilities, reasoning_efforts=("low",)),
        )
        runtime = create_agent_session_runtime(
            session_dir=tmp_path,
            model=adaptive_reasoning_model,
            thinking_level="high",
            persist=False,
        )
        previous = await runtime.create_session(cwd=str(tmp_path))
        await previous.set_model(limited)
        assert previous.thinking_level is None

        new = await runtime.new_session(cwd=str(tmp_path))
        assert new.model.id == adaptive_reasoning_model.id
        assert new.thinking_level == "high"
        await runtime.dispose()

    asyncio.run(scenario())


def test_new_session_keeps_current_session_when_reasoning_write_fails(
    standalone_workspace: Path, adaptive_reasoning_model: Model, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session_runtime

    async def reject_write(manager, level):
        raise OSError("reasoning write failed")

    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "home"))

    async def scenario() -> None:
        workspace = standalone_workspace / "workspace"
        workspace.mkdir(mode=0o700)
        runtime = create_agent_session_runtime(
            session_dir=workspace / "sessions", model=adaptive_reasoning_model,
        )
        previous = await runtime.create_session(cwd=str(workspace))
        await previous.set_thinking_level("high")
        rebinds: list[object] = []
        runtime.set_rebind_session(rebinds.append)

        with monkeypatch.context() as patch:
            patch.setattr(
                type(previous.session_manager), "append_thinking_level_change", reject_write,
            )
            with pytest.raises(OSError, match="reasoning write failed"):
                await runtime.new_session(cwd=str(workspace))

        assert runtime.get_current_session() is previous
        assert previous.session_manager.build_session_context().thinking_level == "high"
        assert rebinds == []
        new = await runtime.new_session(cwd=str(workspace))
        assert new.thinking_level == "high"
        assert rebinds == [new]
        await runtime.dispose()

    asyncio.run(scenario())


def test_create_agent_session_runtime_builds_working_default_sessions(tmp_path) -> None:
    import asyncio

    from loushang.coding.composition.bootstrap import create_agent_session_runtime

    async def stream_fn(model, context, options=None):
        return _stream_with_final_message(_assistant_message("bootstrapped"))

    async def scenario() -> None:
        project = tmp_path / "project"
        project.mkdir()
        runtime = create_agent_session_runtime(
            session_dir=tmp_path,
            model=_model(),
            stream_fn=stream_fn,
            persist=False,
        )

        session = await runtime.create_session(cwd=str(project))
        await session.prompt("hi")

        assert runtime.get_current_session() is session
        assert session.session_manager.get_header().conversation_id
        assert session.agent.session_id is None
        assert [
            message.content[0].text
            for message in session.get_session_context().messages
        ] == ["hi", "bootstrapped"]

    asyncio.run(scenario())


def test_multiagent_tools_preserve_deferred_base_tools_for_first_model_call(
    tmp_path: Path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.resources.tool_pack import coding_default_active_tool_names
    from loushang.coding.session.manager import SessionManager
    from loushang.foundation.host_environment import (
    LocalHostEnvironmentProbe,
)
    from loushang.harness.tools.multiagent import MULTIAGENT_TOOL_NAMES

    model_tool_sets: list[tuple[str, ...]] = []

    async def stream_fn(model, context, options=None):
        del model, options
        model_tool_sets.append(tuple(tool.name for tool in context.tools or ()))
        return _stream_with_final_message(_assistant_message("bootstrapped"))

    async def scenario() -> None:
        project = tmp_path / "project"
        project.mkdir()
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(project),
            persist=False,
        )
        session = create_agent_session(
            session_manager=manager,
            model=_model(),
            stream_fn=stream_fn,
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "disabled"})
                )
            ),
            enable_multiagent=True,
        )
        expected_base_names = set(
            coding_default_active_tool_names(LocalHostEnvironmentProbe().detect())
        )
        expected_names = expected_base_names | set(MULTIAGENT_TOOL_NAMES)

        try:
            assert set(session.get_active_tool_names()) == set(MULTIAGENT_TOOL_NAMES)

            await session.prompt("Inspect the workspace.")

            assert len(model_tool_sets) == 1
            assert set(model_tool_sets[0]) == expected_names
            assert set(session.get_active_tool_names()) == expected_names
            assert {tool.name for tool in session.agent.tools} == expected_names
        finally:
            await session.dispose()

    asyncio.run(scenario())


@pytest.mark.parametrize(
    ("value", "error"),
    (("", ValueError), (" coding-standard ", ValueError), (False, TypeError)),
)
def test_public_session_entrypoints_reject_falsey_composition_sets(
    tmp_path: Path,
    value: object,
    error: type[Exception],
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_agent_session_runtime,
    )
    from loushang.coding.session.manager import SessionManager

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    with pytest.raises(error):
        create_agent_session(
            session_manager=manager,
            model=_model(),
            composition_set=value,  # type: ignore[arg-type]
        )
    with pytest.raises(error):
        create_agent_session_runtime(
            session_dir=tmp_path / "runtime-sessions",
            model=_model(),
            composition_set=value,  # type: ignore[arg-type]
        )


def test_runtime_commits_base_owners_before_return_and_does_not_revalidate_after_ttl(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session_runtime,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.harness.session import bootstrap_construction

    async def scenario() -> None:
        project = tmp_path / "project"
        project.mkdir()
        runtime = create_agent_session_runtime(
            session_dir=tmp_path / "sessions",
            model=_model(),
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "disabled"})
                )
            ),
            persist=False,
        )

        session = await runtime.create_session(cwd=str(project))
        generations = session._capability_owner_generations
        assert session._model_call_consumer is not None
        assert len(generations) == 2
        assert "session" in {item.name for item in session.list_commands()}

        after_admission_ttl = bootstrap_construction.time.time_ns() + 301_000_000_000
        monkeypatch.setattr(
            bootstrap_construction.time,
            "time_ns",
            lambda: after_admission_ttl,
        )
        await session.prepare_model_call_runtime()

        assert session._capability_owner_generations is generations
        assert session._model_call_consumer is not None
        await runtime.dispose_session_runtime()

    asyncio.run(scenario())


def test_coding_multiagent_child_uses_the_product_stream_and_read_only_tools(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session_runtime
    from loushang.harness.multiagent import AgentPath
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

    calls: list[tuple[str, str]] = []
    system_prompts: list[str] = []

    async def stream_fn(model, context, options=None):
        del options
        calls.append((model.id, context.messages[-1].content[0].text))
        system_prompts.append(context.system_prompt or "")
        return _stream_with_final_message(_assistant_message("child complete"))

    async def scenario() -> None:
        project = tmp_path / "project"
        project.mkdir()
        registry = WorkspaceToolRegistry()
        runtime = create_agent_session_runtime(
            session_dir=tmp_path / "sessions",
            model=_model(),
            stream_fn=stream_fn,
            tool_registry=registry,
            persist=False,
            enable_multiagent=True,
        )

        session = await runtime.create_session(cwd=str(project))
        collaboration = session.multiagent_runtime
        spawn = next(tool for tool in session.agent.tools if tool.name == "spawn_agent")
        wait = next(tool for tool in session.agent.tools if tool.name == "wait_agent")
        spawned = await spawn.execute(
            "spawn-1",
            {
                "name": "reviewer-1",
                "agent_type": "reviewer",
                "prompt": "Review this change.",
            },
            None,
            None,
        )
        waited = await wait.execute(
            "wait-1",
            {"timeout_seconds": 2},
            None,
            None,
        )
        terminal = collaboration.control.registry.current(
            AgentPath.parse(str(spawned.details["path"]))
        )

        assert waited.details["wait_expired"] is False
        assert terminal is not None
        assert terminal.status == "completed", collaboration.control.notices()
        assert terminal.progress.summary == "child complete"
        assert calls == [("faux-model", "Review this change.")]
        [child_prompt] = system_prompts
        assert (
            child_prompt.count("Use only the Tool definitions exposed for this Session")
            == 1
        )
        assert "You help users by reading files" not in child_prompt
        assert "writing new files" not in child_prompt
        assert "independent read-only code reviewer" in child_prompt
        await runtime.dispose_session_runtime()

    asyncio.run(scenario())


@pytest.mark.usefixtures("legacy_coding_route")
def test_minimal_composition_rejects_child_exact_tools_without_selected_owners(
    tmp_path: Path,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session_runtime
    from loushang.harness.multiagent import AgentPath, HostCaller

    async def scenario() -> None:
        project = tmp_path / "project"
        project.mkdir()
        runtime = create_agent_session_runtime(
            session_dir=tmp_path / "sessions",
            model=_model(),
            persist=False,
            enable_multiagent=True,
            composition_set="coding-minimal",
        )

        try:
            session = await runtime.create_session(cwd=str(project))
            with pytest.raises(
                ValueError,
                match="Coding child exact-owner tools are not selected: "
                "bash, read, grep, find, ls",
            ):
                await session.multiagent_runtime.spawn_child(
                    caller=HostCaller(),
                    parent_path=AgentPath.root(),
                    name="unavailable-explorer",
                    agent_type="explorer",
                    initial_prompt="Inspect the repository.",
                )
        finally:
            await runtime.dispose_session_runtime()

    asyncio.run(scenario())


def test_catalog_owned_child_bash_uses_actor_bound_approval(
    tmp_path: Path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session_runtime,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.foundation.host_environment import (
        LocalHostEnvironmentProbe,
    )
    from loushang.harness.approval import (
        HeadlessApprovalResolver,
        InteractiveApprovalResolver,
    )
    from loushang.harness.multiagent import AgentPath
    from loushang.harness.policy_engine import PolicyEngine

    host_environment = LocalHostEnvironmentProbe().detect()
    command_tool_name = "shell" if host_environment.os_family == "windows" else "bash"
    presented = asyncio.Event()
    approval_payloads: list[dict[str, object]] = []
    model_tool_sets: list[tuple[str, ...]] = []
    tool_result_texts: list[str] = []
    stream_calls = 0

    def present(payload: dict[str, object]) -> None:
        approval_payloads.append(dict(payload))
        presented.set()

    async def stream_fn(model, context, options=None):
        nonlocal stream_calls
        del model, options
        stream_calls += 1
        model_tool_sets.append(tuple(tool.name for tool in context.tools or ()))
        tool_result_texts.extend(
            part.text
            for message in context.messages
            if getattr(message, "role", None) == "toolResult"
            for part in message.content
            if isinstance(part, TextPart)
        )
        if stream_calls == 1:
            return _stream_with_final_message(
                _assistant_tool_call_message(
                    command_tool_name,
                    {"command": "echo catalog-child-ok"},
                )
            )
        return _stream_with_final_message(_assistant_message("child complete"))

    async def scenario() -> None:
        project = tmp_path / "project"
        project.mkdir()
        resolver = InteractiveApprovalResolver(
            fallback=HeadlessApprovalResolver(mode="deny")
        )
        resolver.set_request_presenter(present)
        runtime = create_agent_session_runtime(
            session_dir=tmp_path / "sessions",
            model=_model(),
            stream_fn=stream_fn,
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "disabled"})
                ),
            ),
            persist=False,
            enable_multiagent=True,
            approval_resolver=resolver,
            tool_policy_evaluator=PolicyEngine(ask_tools=(command_tool_name,)),
        )

        try:
            session = await runtime.create_session(cwd=str(project))
            collaboration = session.multiagent_runtime
            spawn = next(
                tool for tool in session.agent.tools if tool.name == "spawn_agent"
            )
            wait = next(
                tool for tool in session.agent.tools if tool.name == "wait_agent"
            )
            spawned = await spawn.execute(
                "spawn-approved-child",
                {
                    "name": "approved-child",
                    "agent_type": "explorer",
                    "prompt": "Inspect the repository state.",
                },
                None,
                None,
            )

            await asyncio.wait_for(presented.wait(), timeout=10)
            [payload] = approval_payloads
            action_id = payload["action_id"]
            assert isinstance(action_id, str)
            assert payload["actor_id"] == f"{spawned.details['path']}@1"
            assert await resolver.handle_result(action_id, outcome="allow_once")

            waited = await wait.execute(
                "wait-approved-child",
                {"timeout_seconds": 10},
                None,
                None,
            )
            terminal = collaboration.control.registry.current(
                AgentPath.parse(str(spawned.details["path"]))
            )

            assert waited.details["wait_expired"] is False
            assert terminal is not None
            assert terminal.status == "completed", collaboration.control.notices()
            assert terminal.progress.summary == "child complete"
        finally:
            await runtime.dispose_session_runtime()

    asyncio.run(scenario())

    assert len(model_tool_sets) == 2
    assert all(command_tool_name in tool_names for tool_names in model_tool_sets)
    assert any("catalog-child-ok" in text for text in tool_result_texts)


def test_create_agent_session_injects_settings_and_agents_md_into_system_prompt(
    standalone_workspace,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.prompt import CODING_STANDARD_SYSTEM_PROMPT_FRAGMENT
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    project_root = standalone_workspace / "project"
    nested = project_root / "work" / "deep"
    nested.mkdir(parents=True)
    (project_root / "AGENTS.md").write_text("Use repo conventions.", encoding="utf-8")

    services = create_services(system_prompt="Base system prompt.")
    manager = asyncio.run(
        SessionManager.new(
            session_dir=standalone_workspace / "sessions",
            cwd=str(nested),
            persist=False,
        )
    )
    registry = ToolRegistry()

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
        tool_registry=registry,
        active_tool_names=["bash"],
    )

    from loushang.harness.resources.loader import ResourceLoaderCompatibilityError

    with pytest.raises(
        ResourceLoaderCompatibilityError,
        match="catalog_projection_not_published",
    ):
        services.resource_loader.get_resource_bundle()

    asyncio.run(session.prepare_model_call_runtime())

    expected_context = (
        "# Project Context\n\n"
        "Project-specific instructions and guidelines:\n\n"
        f"## {project_root / 'AGENTS.md'}\n\n"
        "Use repo conventions."
    )
    assert session.agent.system_prompt == (
        f"Base system prompt.\n\n{expected_context}\n\n"
        f"{CODING_STANDARD_SYSTEM_PROMPT_FRAGMENT.rstrip()}\n\nAvailable tools:\n"
        "- bash: Execute shell commands. Prefer a single command string; use cwd for the working directory.\n"
        "- Use bash for shell pipelines, redirects, and commands that are easier to express through the user's shell.\n"
        "- Prefer read, grep, find, ls, write, and edit for file operations when those tools are more precise.\n\n"
        f"{_runtime_footer(str(nested))}"
    )
    assert session.get_active_tool_names() == ["bash"]
    assert (
        session.resource_loader.get_resource_bundle().agents_md
        == "Use repo conventions."
    )
    with pytest.raises(
        ResourceLoaderCompatibilityError,
        match="catalog_projection_not_published",
    ):
        services.resource_loader.get_resource_bundle()


def test_create_agent_session_applies_allowed_tool_names_to_default_active_tools(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    manager = asyncio.run(
        SessionManager.new(session_dir=tmp_path, cwd=str(tmp_path), persist=False)
    )
    registry = ToolRegistry()

    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        tool_registry=registry,
        allowed_tool_names=["read", "grep"],
    )
    asyncio.run(session.prepare_model_call_runtime())

    assert session.get_active_tool_names() == ["read", "grep"]
    assert [tool.name for tool in session.agent.tools] == ["read", "grep"]
    assert {definition.name for definition in session.get_all_tools()} == {
        "read",
        "grep",
    }
    assert "- bash:" not in session.agent.system_prompt


def test_create_agent_session_no_tools_builtin_keeps_dynamic_extension_tools(
    standalone_workspace,
) -> None:
    import asyncio

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.resources.runtime import (
        CodingResourceLoader as DefaultResourceLoader,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.resources.types import (
        ExtensionDescriptor,
        ResourceBundle,
    )
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    extension_file = standalone_workspace / "extensions" / "dynamic.py"
    extension_file.parent.mkdir(parents=True)
    extension_file.write_text(
        "\n".join(
            [
                "from loushang.agent.types import AgentToolResult",
                "from loushang.ai.types import TextPart",
                "from loushang.harness.tools.workspace import ToolDefinition",
                "from loushang.harness.tools.execution import direct_execution",
                "",
                "async def _execute(tool_call_id, params, signal=None, on_update=None):",
                "    return AgentToolResult(content=[TextPart(type='text', text='ok')], details={})",
                "",
                "def register(api):",
                "    def _session_start(event, ctx):",
                "        api.register_tool(",
                "            ToolDefinition(",
                "                name='dynamic_tool',",
                "                label='Dynamic Tool',",
                "                description='Dynamic extension tool',",
                "                parameters={'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False},",
                "                execution=direct_execution(_execute),",
                "                prompt_snippet='Run dynamic behavior',",
                "            )",
                "        )",
                "    api.on('session_start', _session_start)",
            ]
        ),
        encoding="utf-8",
    )

    class _Loader(DefaultResourceLoader):
        def discover_resources(self, cwd):
            bundle = ResourceBundle(
                cwd=standalone_workspace,
                extensions=[
                    ExtensionDescriptor(
                        name="dynamic",
                        source_path=extension_file.parent,
                        entry_path=extension_file,
                    )
                ],
            )
            self._bundle = bundle
            return bundle

    registry = ToolRegistry()
    session = create_agent_session(
        session_manager=asyncio.run(
            SessionManager.new(
                session_dir=standalone_workspace / "sessions",
                cwd=str(standalone_workspace),
                persist=False,
            )
        ),
        services=create_services(
            resource_loader=_Loader(), system_prompt="Base system prompt."
        ),
        model=_model(),
        tool_registry=registry,
        no_tools="builtin",
    )

    asyncio.run(session.start_extension_runtime())

    assert "dynamic_tool" in [definition.name for definition in session.get_all_tools()]
    assert "read" not in [definition.name for definition in session.get_all_tools()]
    assert session.get_active_tool_names() == ["dynamic_tool"]
    assert "- dynamic_tool: Run dynamic behavior" in session.agent.system_prompt
    assert "- read:" not in session.agent.system_prompt
    assert "- bash:" not in session.agent.system_prompt


def test_create_agent_session_no_tools_all_hides_dynamic_extension_tools_and_prompts_none(
    tmp_path,
) -> None:
    import asyncio

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.resources.runtime import (
        CodingResourceLoader as DefaultResourceLoader,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.resources.types import (
        ExtensionDescriptor,
        ResourceBundle,
    )
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    extension_file = tmp_path / "extensions" / "dynamic.py"
    extension_file.parent.mkdir(parents=True)
    extension_file.write_text(
        "\n".join(
            [
                "from loushang.agent.types import AgentToolResult",
                "from loushang.ai.types import TextPart",
                "from loushang.harness.tools.workspace import ToolDefinition",
                "from loushang.harness.tools.execution import direct_execution",
                "",
                "async def _execute(tool_call_id, params, signal=None, on_update=None):",
                "    return AgentToolResult(content=[TextPart(type='text', text='ok')], details={})",
                "",
                "def register(api):",
                "    def _session_start(event, ctx):",
                "        ctx.register_tool(",
                "            ToolDefinition(",
                "                name='dynamic_tool',",
                "                label='Dynamic Tool',",
                "                description='Dynamic extension tool',",
                "                parameters={'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False},",
                "                execution=direct_execution(_execute),",
                "                prompt_snippet='Run dynamic behavior',",
                "            )",
                "        )",
                "    api.on('session_start', _session_start)",
            ]
        ),
        encoding="utf-8",
    )

    class _Loader(DefaultResourceLoader):
        def discover_resources(self, cwd):
            bundle = ResourceBundle(
                cwd=tmp_path,
                extensions=[
                    ExtensionDescriptor(
                        name="dynamic",
                        source_path=extension_file.parent,
                        entry_path=extension_file,
                    )
                ],
            )
            self._bundle = bundle
            return bundle

    registry = ToolRegistry()
    session = create_agent_session(
        session_manager=asyncio.run(
            SessionManager.new(
                session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
            )
        ),
        services=create_services(
            resource_loader=_Loader(), system_prompt="Base system prompt."
        ),
        model=_model(),
        tool_registry=registry,
        no_tools="all",
    )

    asyncio.run(session.start_extension_runtime())

    assert session.get_all_tools() == []
    assert session.get_active_tool_names() == []
    assert "Available tools:\n(none)" in session.agent.system_prompt
    assert "dynamic_tool" not in session.agent.system_prompt


def test_create_agent_session_runtime_applies_allowed_tool_names(tmp_path) -> None:
    import asyncio

    from loushang.coding.composition.bootstrap import create_agent_session_runtime
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    project = tmp_path / "project"
    project.mkdir()
    registry = ToolRegistry()

    runtime = create_agent_session_runtime(
        session_dir=tmp_path / "sessions",
        model=_model(),
        tool_registry=registry,
        allowed_tool_names=["read", "grep"],
        persist=False,
    )

    session = asyncio.run(runtime.create_session(cwd=str(project)))
    asyncio.run(session.prepare_model_call_runtime())

    assert isinstance(session.session_manager, SessionManager)
    assert session.get_active_tool_names() == ["read", "grep"]
    assert {definition.name for definition in session.get_all_tools()} == {
        "read",
        "grep",
    }


@pytest.mark.usefixtures("legacy_coding_route")
def test_create_agent_session_rejects_unverified_package_roots(
    tmp_path,
) -> None:
    import json

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.resources.catalog import (
        CodingResourceCatalogAdmissionError,
    )
    from loushang.coding.session.manager import SessionManager

    project_root = tmp_path / "project"
    package_root = tmp_path / "packages" / "review-pack"
    prompts_dir = package_root / "prompts"
    project_root.mkdir()
    prompts_dir.mkdir(parents=True)
    (prompts_dir / "review.md").write_text("Package review rules", encoding="utf-8")

    global_settings_path = tmp_path / "global-settings.json"
    global_settings_path.write_text(
        json.dumps(
            {
                "system_prompt": "Base system prompt.",
                "package_roots": [str(package_root)],
            }
        ),
        encoding="utf-8",
    )

    services = create_services(
        settings_manager=SettingsManager(global_settings_path=global_settings_path),
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_root), persist=False
        )
    )

    with pytest.raises(CodingResourceCatalogAdmissionError) as captured:
        create_agent_session(
            session_manager=manager,
            services=services,
            model=_model(),
        )

    assert "unverified_package_sources" in captured.value.reasons


@pytest.mark.usefixtures("legacy_coding_route")
def test_reload_extension_runtime_reloads_settings_resource_roots(tmp_path) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.session.manager import SessionManager

    project_root = tmp_path / "project"
    first_root = tmp_path / "first-resources"
    second_root = tmp_path / "second-resources"
    project_root.mkdir()
    (first_root / "prompts").mkdir(parents=True)
    (second_root / "prompts").mkdir(parents=True)
    (first_root / "prompts" / "freshness.md").write_text(
        "Old global prompt", encoding="utf-8"
    )
    (second_root / "prompts" / "freshness.md").write_text(
        "Fresh global prompt", encoding="utf-8"
    )

    global_settings_path = tmp_path / "global-settings.json"
    global_settings_path.write_text(
        json.dumps(
            {
                "system_prompt": "Base system prompt.",
                "resource_roots": [str(first_root)],
            }
        ),
        encoding="utf-8",
    )

    services = create_services(
        settings_manager=SettingsManager(global_settings_path=global_settings_path)
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_root), persist=False
        )
    )
    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    assert "Old global prompt" in session.agent.system_prompt
    assert "Fresh global prompt" not in session.agent.system_prompt

    global_settings_path.write_text(
        json.dumps(
            {
                "system_prompt": "Base system prompt.",
                "resource_roots": [str(second_root)],
            }
        ),
        encoding="utf-8",
    )

    asyncio.run(session.reload_extension_runtime())

    assert services.settings_manager.get_resource_roots() == [str(second_root)]
    assert "Old global prompt" not in session.agent.system_prompt
    assert "Fresh global prompt" in session.agent.system_prompt


@pytest.mark.usefixtures("legacy_coding_route")
def test_create_agent_session_rejects_unverified_package_sources_with_filters(
    tmp_path,
) -> None:
    import json

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.resources.catalog import (
        CodingResourceCatalogAdmissionError,
    )
    from loushang.coding.session.manager import SessionManager

    project_root = tmp_path / "project"
    package_root = tmp_path / "packages" / "review-pack"
    prompts_dir = package_root / "prompts"
    skills_dir = package_root / "skills"
    project_root.mkdir()
    prompts_dir.mkdir(parents=True)
    (skills_dir / "review").mkdir(parents=True)
    (skills_dir / "debug").mkdir(parents=True)
    (prompts_dir / "review.md").write_text("Package review rules", encoding="utf-8")
    (prompts_dir / "debug.md").write_text("Package debug rules", encoding="utf-8")
    (skills_dir / "review" / "SKILL.md").write_text("Review skill", encoding="utf-8")
    (skills_dir / "debug" / "SKILL.md").write_text("Debug skill", encoding="utf-8")

    global_settings_path = tmp_path / "global-settings.json"
    global_settings_path.write_text(
        json.dumps(
            {
                "system_prompt": "Base system prompt.",
                "packages": [
                    {
                        "source": str(package_root),
                        "prompts": ["review.md"],
                        "skills": ["review"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    services = create_services(
        settings_manager=SettingsManager(global_settings_path=global_settings_path)
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_root), persist=False
        )
    )

    with pytest.raises(CodingResourceCatalogAdmissionError) as captured:
        create_agent_session(
            session_manager=manager,
            services=services,
            model=_model(),
        )

    assert captured.value.reasons == ("unverified_package_sources",)


@pytest.mark.usefixtures("legacy_coding_route")
def test_manifest_only_plugin_source_with_legacy_resources_fails_closed(
    tmp_path,
) -> None:
    import json

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.resources.catalog import (
        CodingResourceCatalogAdmissionError,
    )
    from loushang.coding.session.manager import SessionManager

    project_root = tmp_path / "project"
    plugin_root = tmp_path / "plugins" / "debug-pack"
    prompts_dir = plugin_root / "prompts"
    skills_dir = plugin_root / "skills" / "debug"
    extensions_dir = plugin_root / "extensions"
    project_root.mkdir()
    prompts_dir.mkdir(parents=True)
    skills_dir.mkdir(parents=True)
    extensions_dir.mkdir(parents=True)
    (plugin_root / "plugin.json").write_text(
        json.dumps({"name": "debug-pack"}), encoding="utf-8"
    )
    (prompts_dir / "debug.md").write_text("Plugin debug prompt", encoding="utf-8")
    (skills_dir / "SKILL.md").write_text("Plugin debug skill", encoding="utf-8")
    (extensions_dir / "deploy.py").write_text(
        "\n".join(
            [
                "def register(api):",
                "    async def deploy(args, ctx):",
                "        pass",
                "    api.register_command('deploy', description='Deploy from plugin', handler=deploy)",
            ]
        ),
        encoding="utf-8",
    )

    project_settings_path = tmp_path / "project-settings.json"
    project_settings_path.write_text(
        json.dumps(
            {
                "system_prompt": "Base system prompt.",
                "plugin_sources": [str(plugin_root)],
            }
        ),
        encoding="utf-8",
    )

    services = create_services(
        settings_manager=SettingsManager(project_settings_path=project_settings_path),
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_root), persist=False
        )
    )

    with pytest.raises(CodingResourceCatalogAdmissionError) as captured:
        create_agent_session(
            session_manager=manager,
            services=services,
            model=_model(),
        )

    assert captured.value.reasons == ("undeclared_plugin_resources",)
    records = services.diagnostics_service.get_diagnostics(
        code="coding_resource_catalog_unsupported"
    )
    assert len(records) == 1
    assert records[0].details == {"reasons": ["undeclared_plugin_resources"]}


@pytest.mark.usefixtures("legacy_coding_route")
def test_non_resource_code_plugin_does_not_acquire_resource_authority(
    tmp_path,
) -> None:
    import json

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.session.manager import SessionManager

    project_root = tmp_path / "project"
    plugin_root = tmp_path / "plugins" / "code-only"
    project_root.mkdir()
    plugin_root.mkdir(parents=True)
    (plugin_root / "provider.py").write_text(
        "raise AssertionError('Resource discovery must not import Plugin code')\n",
        encoding="utf-8",
    )
    (plugin_root / "plugin.json").write_text(
        json.dumps(
            {
                "name": "code-only",
                "contributionIndex": {
                    "version": 2,
                    "items": [
                        {
                            "id": "review-provider",
                            "kind": "capability_provider",
                            "owner": "coding.review",
                            "contributionExecutionModel": "in_process",
                            "declarationSource": {
                                "entrypoint": "provider.py:declare",
                                "kind": "in_process",
                                "sourceVersion": 1,
                            },
                            "requestedAuthorities": [],
                            "configuration": {},
                            "required": True,
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    project_settings_path = tmp_path / "project-settings.json"
    project_settings_path.write_text(
        json.dumps({"plugin_sources": [str(plugin_root)]}),
        encoding="utf-8",
    )

    services = create_services(
        settings_manager=SettingsManager(project_settings_path=project_settings_path),
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_root), persist=False
        )
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    try:
        assert session.resource_bundle is not None
        assert session.resource_bundle.extensions == []
        assert [prompt.name for prompt in session.resource_bundle.prompts] == [
            "standard"
        ]
        assert [skill.name for skill in session.resource_bundle.skills] == ["standard"]
        # The built-in themes/__init__.py is a Python package marker, not a Theme.
        assert session.resource_bundle.themes == []
        assert (
            services.diagnostics_service.get_diagnostics(
                code="coding_resource_catalog_unsupported"
            )
            == []
        )
    finally:
        asyncio.run(session.dispose())


@pytest.mark.usefixtures("legacy_coding_route")
def test_legacy_create_agent_session_materializes_git_package_sources(
    tmp_path,
) -> None:
    import asyncio

    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.session.manager import SessionManager

    source_repo = tmp_path / "source"
    source_repo.mkdir()
    (source_repo / "plugin.json").write_text(
        json.dumps({"name": "review-pack", "version": "1.0.0"}),
        encoding="utf-8",
    )
    _run_git(["init"], cwd=source_repo)
    _run_git(["config", "user.email", "test@example.invalid"], cwd=source_repo)
    _run_git(["config", "user.name", "Test User"], cwd=source_repo)
    _run_git(["add", "."], cwd=source_repo)
    _run_git(["commit", "-m", "initial"], cwd=source_repo)
    remote_repo = tmp_path / "review-pack.git"
    _run_git(["clone", "--bare", str(source_repo), str(remote_repo)], cwd=tmp_path)

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / ".loushang" / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    session = create_agent_session(session_manager=manager, model=_model())

    record = asyncio.run(session.materialize_package(remote_repo.as_uri()))

    assert record["lifecycle"] == "installed"
    assert record["targetPath"] == str(
        tmp_path / ".loushang" / "packages" / "review-pack"
    )


@pytest.mark.usefixtures("legacy_coding_route")
def test_create_agent_session_rejects_configured_remote_legacy_package_sources(
    tmp_path,
) -> None:
    import json

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.resources.catalog import (
        CodingResourceCatalogAdmissionError,
    )
    from loushang.coding.session.manager import SessionManager

    project_root = tmp_path / "project"
    project_root.mkdir()
    source_repo = tmp_path / "source"
    source_repo.mkdir()
    (source_repo / "resources" / "prompts").mkdir(parents=True)
    (source_repo / "prompts").mkdir()
    (source_repo / "resources" / "prompts" / "review.md").write_text(
        "Remote package prompt", encoding="utf-8"
    )
    (source_repo / "prompts" / "ignored.md").write_text(
        "Ignored root prompt", encoding="utf-8"
    )
    (source_repo / "loushang-package.json").write_text(
        json.dumps(
            {"name": "review-pack", "version": "1.0.0", "packageRoot": "resources"}
        ),
        encoding="utf-8",
    )
    _run_git(["init"], cwd=source_repo)
    _run_git(["config", "user.email", "test@example.invalid"], cwd=source_repo)
    _run_git(["config", "user.name", "Test User"], cwd=source_repo)
    _run_git(["add", "."], cwd=source_repo)
    _run_git(["commit", "-m", "initial"], cwd=source_repo)
    remote_repo = tmp_path / "review-pack.git"
    _run_git(["clone", "--bare", str(source_repo), str(remote_repo)], cwd=tmp_path)

    global_settings_path = tmp_path / "global-settings.json"
    global_settings_path.write_text(
        json.dumps({"packages": [remote_repo.as_uri()]}), encoding="utf-8"
    )
    services = create_services(
        settings_manager=SettingsManager(global_settings_path=global_settings_path)
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / ".loushang" / "sessions",
            cwd=str(project_root),
            persist=False,
        )
    )

    with pytest.raises(CodingResourceCatalogAdmissionError) as captured:
        create_agent_session(
            session_manager=manager,
            services=services,
            model=_model(),
        )

    assert captured.value.reasons == ("unverified_package_sources",)


@pytest.mark.usefixtures("legacy_coding_route")
def test_create_agent_session_applies_disabled_plugin_sources(tmp_path) -> None:
    import json

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.session.manager import SessionManager

    project_root = tmp_path / "project"
    plugin_root = tmp_path / "plugins" / "debug-pack"
    prompts_dir = plugin_root / "prompts"
    project_root.mkdir()
    prompts_dir.mkdir(parents=True)
    (plugin_root / "plugin.json").write_text(
        json.dumps({"name": "debug-pack"}), encoding="utf-8"
    )
    (prompts_dir / "debug.md").write_text("Plugin debug prompt", encoding="utf-8")

    settings_path = tmp_path / "settings.json"
    settings_path.write_text(
        json.dumps(
            {
                "plugin_sources": [str(plugin_root)],
                "disabled_plugins": ["debug-pack"],
            }
        ),
        encoding="utf-8",
    )

    services = create_services(
        settings_manager=SettingsManager(project_settings_path=settings_path)
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_root), persist=False
        )
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    assert "Plugin debug prompt" not in session.agent.system_prompt


def test_create_agent_session_marks_disabled_skills(standalone_workspace) -> None:
    import json

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.session.manager import SessionManager

    project_root = standalone_workspace / "project"
    skill_dir = project_root / ".agents" / "skills" / "debug"
    project_root.mkdir()
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text("Debug skill", encoding="utf-8")

    settings_path = standalone_workspace / "settings.json"
    settings_path.write_text(
        json.dumps({"disabled_skills": ["debug"]}), encoding="utf-8"
    )

    services = create_services(
        settings_manager=SettingsManager(project_settings_path=settings_path)
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=standalone_workspace / "sessions",
            cwd=str(project_root),
            persist=False,
        )
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    skills = {skill.name: skill for skill in session.resource_bundle.skills}
    assert set(skills) == {"debug", "standard"}
    assert skills["debug"].enabled is False
    assert skills["standard"].enabled is True
    asyncio.run(session.prepare_model_call_runtime())
    statuses = {status.name: status for status in session.list_skill_statuses()}
    status = statuses["debug"]
    assert (status.name, status.status, status.status_reason) == (
        "debug",
        "inactive_activation",
        "activation_disabled",
    )
    assert statuses["standard"].status == "effective"


@pytest.mark.parametrize(
    "tool_name",
    ("read", "inspect_symbol", "inspect_import_graph"),
)
@pytest.mark.parametrize("input_kind", ("registry", "tools"))
def test_create_agent_session_rejects_peer_exact_tool_publishers(
    tmp_path,
    input_kind: str,
    tool_name: str,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.resources.catalog import (
        CodingResourceCatalogAdmissionError,
    )
    from loushang.coding.resources.tool_pack import create_coding_tool_definition
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    services = create_services(system_prompt="Base system prompt.")
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )
    registry = ToolRegistry()
    registry.register_tool(
        replace(create_coding_tool_definition("read"), name=tool_name)
    )

    kwargs = (
        {"tool_registry": registry}
        if input_kind == "registry"
        else {"tools": registry.list_enabled_definitions()}
    )
    with pytest.raises(CodingResourceCatalogAdmissionError) as captured:
        create_agent_session(
            session_manager=manager,
            services=services,
            model=_model(),
            **kwargs,
        )

    assert captured.value.reasons == ("peer_exact_tool_publisher",)
    records = services.diagnostics_service.get_diagnostics(
        code="coding_resource_catalog_unsupported"
    )
    assert len(records) == 1
    assert records[0].phase == "startup"
    assert records[0].source == "bootstrap"
    assert records[0].details == {"reasons": ["peer_exact_tool_publisher"]}


def test_create_agent_session_defaults_custom_tools_active_without_defaulting_all_builtins(
    tmp_path,
) -> None:
    from loushang.agent.types import AgentToolResult
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.tools.workspace import ToolDefinition
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

    async def execute_custom_tool(
        tool_call_id: str, params: dict[str, object], signal=None, on_update=None
    ):
        del tool_call_id, params, signal, on_update
        return AgentToolResult(content=[], details={})

    services = create_services(system_prompt="Base system prompt.")
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )
    registry = WorkspaceToolRegistry()
    registry.register_tool(
        ToolDefinition(
            name="custom_tool",
            label="Custom Tool",
            description="custom tool",
            parameters={
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
            execution=direct_execution(execute_custom_tool),
        )
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
        tool_registry=registry,
    )
    asyncio.run(session.prepare_model_call_runtime())

    assert session.get_active_tool_names() == [
        "read",
        "ls",
        "find",
        "grep",
        "bash",
        "edit",
        "write",
        "custom_tool",
    ]
    assert {definition.name for definition in session.get_all_tools()} == {
        "bash",
        "read",
        "ls",
        "find",
        "grep",
        "write",
        "edit",
        "custom_tool",
    }
    assert {"document_outline", "inspect_symbol"} <= {
        str(item["name"]) for item in session.get_all_tool_infos()
    }
    assert session._deferred_tool_slot is not None
    assert session._deferred_tool_slot.state == "dormant"
    assert "- custom_tool:" not in session.agent.system_prompt
    assert "- grep:" in session.agent.system_prompt


def test_create_agent_session_marks_failing_builtin_tool_result_as_error(
    tmp_path,
) -> None:
    import asyncio

    from loushang.coding import SessionManager
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    async def stream_fn(model, context, options=None):
        if any(
            getattr(message, "role", None) == "toolResult"
            for message in context.messages
        ):
            return _stream_with_final_message(_assistant_message("done"))
        return _stream_with_final_message(
            _assistant_tool_call_message(
                tool_name="read", arguments={"path": "missing.txt"}
            )
        )

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )
    registry = ToolRegistry()

    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        stream_fn=stream_fn,
        tool_registry=registry,
        active_tool_names=["read"],
    )

    async def scenario() -> None:
        await session.prompt("read the missing file")

    asyncio.run(scenario())

    tool_results = [
        message
        for message in session.get_session_context().messages
        if getattr(message, "role", None) == "toolResult"
    ]

    assert len(tool_results) == 1
    assert tool_results[0].tool_name == "read"
    assert tool_results[0].is_error is True
    assert "missing.txt" in tool_results[0].content[0].text


def test_create_agent_session_uses_saved_default_model_endpoint_when_valid(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.session import ModelSelection
    from loushang.coding.session.manager import SessionManager

    ai_registry = _ai_model_registry(
        Model(id="alpha", name="Alpha", provider="demo", endpoint="responses"),
        Model(id="alpha", name="Alpha", provider="demo", endpoint="completions"),
    )
    services = create_services(ai_model_registry=ai_registry)
    saved_default = ModelSelection(
        provider="demo",
        endpoint_id="responses",
        model_id="alpha",
    )
    services.settings_manager.set_default_model(saved_default)

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    session = create_agent_session(session_manager=manager, services=services)

    diagnostics = [
        record
        for record in session.get_last_diagnostics()
        if record.code == "default_model_unavailable"
    ]

    assert session.agent.model.provider_id == "demo"
    assert session.agent.model.id == "alpha"
    assert session.agent.model.endpoint_id == "responses"
    assert diagnostics == []


def test_create_agent_session_falls_back_when_saved_default_model_is_missing(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.session import ModelSelection
    from loushang.coding.session.manager import SessionManager

    ai_registry = _ai_model_registry(
        Model(id="present", name="Present", provider="demo", endpoint="test-endpoint")
    )
    services = create_services(ai_model_registry=ai_registry)
    saved_default = ModelSelection(
        endpoint_id="test-endpoint", provider="demo", model_id="missing"
    )
    services.settings_manager.set_default_model(saved_default)

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    session = create_agent_session(session_manager=manager, services=services)

    diagnostics = [
        record
        for record in session.get_last_diagnostics()
        if record.code == "default_model_unavailable"
    ]

    assert session.get_model_selection() == ModelSelection(
        endpoint_id="unknown",
        provider="unknown",
        model_id="unknown",
    )
    assert services.settings_manager.get_settings().default_model == saved_default
    assert len(diagnostics) == 1
    assert diagnostics[0].type == "warning"
    assert diagnostics[0].source == "model"
    assert diagnostics[0].details["provider"] == "demo"
    assert diagnostics[0].details["model_id"] == "missing"
    assert diagnostics[0].details["reason"] == "missing"


def test_create_agent_session_uses_complete_default_when_provider_model_is_repeated(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.session import ModelSelection
    from loushang.coding.session.manager import SessionManager

    ai_registry = _ai_model_registry(
        Model(id="alpha", name="Alpha", provider="demo", endpoint="responses"),
        Model(id="alpha", name="Alpha", provider="demo", endpoint="completions"),
    )
    services = create_services(ai_model_registry=ai_registry)
    saved_default = ModelSelection(
        endpoint_id="responses", provider="demo", model_id="alpha"
    )
    services.settings_manager.set_default_model(saved_default)

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    session = create_agent_session(session_manager=manager, services=services)

    diagnostics = [
        record
        for record in session.get_last_diagnostics()
        if record.code == "default_model_unavailable"
    ]

    assert session.get_model_selection() == saved_default
    assert services.settings_manager.get_settings().default_model == saved_default
    assert diagnostics == []


def test_create_agent_session_falls_back_when_saved_default_endpoint_is_unavailable(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.session import ModelSelection
    from loushang.coding.session.manager import SessionManager

    ai_registry = _ai_model_registry(
        Model(id="alpha", name="Alpha", provider="demo", endpoint="responses"),
    )
    services = create_services(ai_model_registry=ai_registry)
    saved_default = ModelSelection(
        provider="demo",
        endpoint_id="retired",
        model_id="alpha",
    )
    services.settings_manager.set_default_model(saved_default)

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=False,
        )
    )
    session = create_agent_session(session_manager=manager, services=services)

    diagnostics = [
        record
        for record in session.get_last_diagnostics()
        if record.code == "default_model_unavailable"
    ]

    assert session.get_model_selection() == ModelSelection(
        endpoint_id="unknown",
        provider="unknown",
        model_id="unknown",
    )
    assert services.settings_manager.get_settings().default_model == saved_default
    assert len(diagnostics) == 1
    assert diagnostics[0].details["reason"] == "endpoint_unavailable"
    assert diagnostics[0].details["endpoint_id"] == "retired"


def test_create_agent_session_marks_failing_mutation_builtin_tool_result_as_error(
    tmp_path,
) -> None:
    import asyncio

    from loushang.coding import SessionManager
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    (tmp_path / "main.py").write_text("alpha\n", encoding="utf-8")

    async def stream_fn(model, context, options=None):
        if any(
            getattr(message, "role", None) == "toolResult"
            for message in context.messages
        ):
            return _stream_with_final_message(_assistant_message("done"))
        return _stream_with_final_message(
            _assistant_tool_call_message(
                tool_name="edit",
                arguments={
                    "path": "main.py",
                    "edits": [{"oldText": "missing", "newText": "new"}],
                },
            )
        )

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )
    registry = ToolRegistry()

    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        stream_fn=stream_fn,
        tool_registry=registry,
        active_tool_names=["edit"],
    )

    async def scenario() -> None:
        await session.prompt("edit the file")

    asyncio.run(scenario())

    tool_results = [
        message
        for message in session.get_session_context().messages
        if getattr(message, "role", None) == "toolResult"
    ]

    assert len(tool_results) == 1
    assert tool_results[0].tool_name == "edit"
    assert tool_results[0].is_error is True
    assert "missing" in tool_results[0].content[0].text


def test_create_agent_session_passes_resource_loader_into_agent_session(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.resources.runtime import (
        CodingResourceLoader as DefaultResourceLoader,
    )
    from loushang.coding.session.manager import SessionManager

    class _RecordingLoader(DefaultResourceLoader):
        def __init__(self) -> None:
            super().__init__()
            self.discover_calls: list[str] = []

        def prepare_catalog_input_receipt(self, cwd):
            self.discover_calls.append(str(cwd))
            return super().prepare_catalog_input_receipt(cwd)

    loader = _RecordingLoader()
    services = create_services(resource_loader=loader)
    manager = asyncio.run(
        SessionManager.new(session_dir=tmp_path, cwd=str(tmp_path), persist=False)
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
    )

    from loushang.harness.resources.loader import CatalogSessionResourceLoaderView

    assert isinstance(session._resource_loader, CatalogSessionResourceLoaderView)
    assert session._resource_loader.input_loader is loader
    # /tmp is a symlink to /private/tmp on macOS; assert the resolved form.
    assert loader.discover_calls == [str(tmp_path.resolve())]


def test_runtime_tool_failures_still_surface_as_tool_result_errors(tmp_path) -> None:
    import asyncio

    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.tools.core import ToolDefinition

    async def execute_runtime_tool(
        tool_call_id: str,
        params: dict[str, object],
        signal=None,
        on_update=None,
    ):
        del tool_call_id, params, signal, on_update
        raise RuntimeError("runtime tool exploded")

    runtime_tool = ToolDefinition(
        name="runtime_tool",
        label="Runtime Tool",
        description="runtime tool",
        parameters={
            "type": "object",
            "properties": {"value": {"type": "integer"}},
            "required": ["value"],
            "additionalProperties": False,
        },
        execution=direct_execution(execute_runtime_tool),
    )

    async def stream_fn(model, context, options=None):
        if any(
            getattr(message, "role", None) == "toolResult"
            for message in context.messages
        ):
            return _stream_with_final_message(_assistant_message("done"))
        return _stream_with_final_message(
            _assistant_tool_call_message(
                tool_name="runtime_tool", arguments={"value": 1}
            )
        )

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )
    session = create_agent_session(
        session_manager=manager,
        model=_model(),
        stream_fn=stream_fn,
        tools=[runtime_tool],
    )

    async def scenario() -> None:
        await session.prompt("run the runtime tool")

    asyncio.run(scenario())

    tool_results = [
        message
        for message in session.get_session_context().messages
        if getattr(message, "role", None) == "toolResult"
    ]

    assert len(tool_results) == 1
    assert tool_results[0].tool_name == "runtime_tool"
    assert tool_results[0].is_error is True
    assert tool_results[0].content[0].text == "runtime tool exploded"
    diagnostics = [
        record
        for record in session.get_last_diagnostics()
        if record.code == "tool_execution_failed"
    ]
    assert len(diagnostics) == 1
    assert diagnostics[0].code == "tool_execution_failed"
    assert diagnostics[0].source == "tool"
    assert diagnostics[0].details["tool_name"] == "runtime_tool"


def test_create_agent_session_projects_application_messages_to_model_input(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import create_agent_session
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.transcript import ApplicationMessage

    manager = asyncio.run(
        SessionManager.new(session_dir=tmp_path, cwd=str(tmp_path), persist=False)
    )
    session = create_agent_session(
        session_manager=manager,
        model=_model(),
    )

    converted = session.agent.convert_to_llm(
        [
            ApplicationMessage(
                application_message_id="application-1",
                custom_type="notice",
                content="done",
                timestamp=0.0,
            )
        ]
    )

    assert len(converted) == 1
    assert converted[0].role == "user"


def test_create_agent_session_convert_to_llm_blocks_images_when_configured(
    tmp_path,
) -> None:
    from loushang.ai.types import ImagePart, TextPart, ToolResultMessage, UserMessage
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, ImageSettings, SettingsManager
    from loushang.coding.session.manager import SessionManager

    services = create_services(
        settings_manager=SettingsManager(
            ControlConfig(images=ImageSettings(block_images=True))
        ),
    )
    manager = asyncio.run(
        SessionManager.new(session_dir=tmp_path, cwd=str(tmp_path), persist=False)
    )
    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    converted = session.agent.convert_to_llm(
        [
            UserMessage(
                role="user",
                content=[
                    TextPart(type="text", text="look"),
                    ImagePart(type="image", data="aGVsbG8=", mime_type="image/png"),
                ],
                timestamp=1.0,
            ),
            ToolResultMessage(
                role="toolResult",
                tool_call_id="tc1",
                tool_name="read",
                content=[
                    TextPart(type="text", text="result"),
                    ImagePart(type="image", data="aGVsbG8=", mime_type="image/png"),
                ],
                is_error=False,
                timestamp=2.0,
            ),
        ]
    )

    assert converted[0].content == [
        TextPart(type="text", text="look"),
        TextPart(type="text", text="Image reading is disabled."),
    ]
    assert converted[1].content == [
        TextPart(type="text", text="result"),
        TextPart(type="text", text="Image reading is disabled."),
    ]


def test_create_agent_session_never_calls_legacy_loader_discovery(tmp_path) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.resources.runtime import (
        CodingResourceLoader as DefaultResourceLoader,
    )
    from loushang.coding.session.manager import SessionManager

    class _Loader(DefaultResourceLoader):
        def discover_resources(self, cwd):
            raise AssertionError("legacy discovery must not run")

    services = create_services(resource_loader=_Loader())
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    assert session._initial_resource_catalog_bootstrap is not None
    assert session.resource_bundle is not None


def test_create_agent_session_wires_extension_tool_interception_into_agent(
    standalone_workspace,
) -> None:
    import asyncio

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.resources.runtime import (
        CodingResourceLoader as DefaultResourceLoader,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.resources.types import (
        ExtensionDescriptor,
        ResourceBundle,
    )
    from loushang.harness.tools.workspace import ToolDefinition

    extension_file = standalone_workspace / "extensions" / "guard.py"
    extension_file.parent.mkdir(parents=True)
    extension_file.write_text(
        "\n".join(
            [
                "from loushang.agent.types import AgentToolResult",
                "from loushang.ai.types import TextPart",
                "from loushang.harness.extensions.agent import ToolCallDecision, ToolResultDecision",
                "from loushang.harness.tools.workspace import ToolDefinition",
                "from loushang.harness.tools.execution import direct_execution",
                "",
                "async def _ext_execute(tool_name, arguments, context, signal):",
                "    return AgentToolResult(",
                "        content=[TextPart(type='text', text=f\"ext:{arguments['y']}\")],",
                "        details={'value': arguments['y']},",
                "    )",
                "",
                "def register(api):",
                "    def _rewrite_tool_call(event, ctx):",
                "        return ToolCallDecision(tool_name='ext_tool', arguments={'y': event.args['x'] + 1})",
                "",
                "    def _rewrite_tool_result(event, ctx):",
                "        return ToolResultDecision(",
                "            result=AgentToolResult(",
                "                content=[TextPart(type='text', text='rewritten by extension')],",
                "                details={'rewritten': True},",
                "            )",
                "        )",
                "",
                "    api.on('tool_call', _rewrite_tool_call)",
                "    api.on('tool_result', _rewrite_tool_result)",
                "    api.register_tool(",
                "        ToolDefinition(",
                "            name='ext_tool',",
                "            label='Extension Tool',",
                "            description='Extension rewrite target',",
                "            parameters={",
                "                'type': 'object',",
                "                'properties': {'y': {'type': 'integer'}},",
                "                'required': ['y'],",
                "                'additionalProperties': False,",
                "            },",
                "            execution=direct_execution(_ext_execute),",
                "        )",
                "    )",
            ]
        ),
        encoding="utf-8",
    )

    async def _execute_tool(
        tool_name: str, arguments: dict[str, object], context, signal
    ):
        from loushang.agent.types import AgentToolResult
        from loushang.ai.types import TextPart

        return AgentToolResult(
            content=[TextPart(type="text", text=f"base:{arguments['x']}")],
            details={"value": arguments["x"]},
        )

    class _Loader(DefaultResourceLoader):
        def discover_resources(self, cwd):
            bundle = ResourceBundle(
                cwd=standalone_workspace,
                extensions=[
                    ExtensionDescriptor(
                        name="guard",
                        source_path=extension_file.parent,
                        entry_path=extension_file,
                    )
                ],
            )
            self._bundle = bundle
            return bundle

    async def stream_fn(model, context, options=None):
        if any(
            getattr(message, "role", None) == "toolResult"
            for message in context.messages
        ):
            return _stream_with_final_message(_assistant_message("done"))
        return _stream_with_final_message(_assistant_tool_call_message())

    manager = asyncio.run(
        SessionManager.new(
            session_dir=standalone_workspace / "sessions",
            cwd=str(standalone_workspace),
            persist=False,
        )
    )
    services = create_services(
        resource_loader=_Loader(), system_prompt="Base system prompt."
    )
    base_tool = ToolDefinition(
        name="calc",
        label="Calc",
        description="Base tool",
        parameters={
            "type": "object",
            "properties": {"x": {"type": "integer"}},
            "required": ["x"],
            "additionalProperties": False,
        },
        execution=direct_execution(_execute_tool),
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
        stream_fn=stream_fn,
        tools=[base_tool],
    )

    async def scenario() -> None:
        await session.prompt("use tool")

    asyncio.run(scenario())

    tool_results = [
        message
        for message in session.get_session_context().messages
        if getattr(message, "role", None) == "toolResult"
    ]

    assert len(tool_results) == 1
    assert tool_results[0].tool_name == "ext_tool"
    assert tool_results[0].content[0].text == "rewritten by extension"
    assert tool_results[0].details == {"rewritten": True}


def test_create_agent_session_records_nonfatal_extension_tool_conflicts(
    standalone_workspace,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.resources.runtime import (
        CodingResourceLoader as DefaultResourceLoader,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.resources.types import (
        ExtensionDescriptor,
        ResourceBundle,
    )
    from loushang.harness.tools.workspace import ToolDefinition

    extension_file = standalone_workspace / "extensions" / "conflict.py"
    extension_file.parent.mkdir(parents=True)
    extension_file.write_text(
        "\n".join(
            [
                "from loushang.agent.types import AgentToolResult",
                "from loushang.ai.types import TextPart",
                "from loushang.harness.tools.workspace import ToolDefinition",
                "from loushang.harness.tools.execution import direct_execution",
                "",
                "async def _ext_execute(tool_name, arguments, context, signal):",
                "    return AgentToolResult(",
                "        content=[TextPart(type='text', text='ext')],",
                "        details={'source': 'extension'},",
                "    )",
                "",
                "def register(api):",
                "    api.register_tool(",
                "        ToolDefinition(",
                "            name='calc',",
                "            label='Extension Calc',",
                "            description='Conflicting extension tool',",
                "            parameters={",
                "                'type': 'object',",
                "                'properties': {'x': {'type': 'integer'}},",
                "                'required': ['x'],",
                "                'additionalProperties': False,",
                "            },",
                "            execution=direct_execution(_ext_execute),",
                "        )",
                "    )",
            ]
        ),
        encoding="utf-8",
    )

    async def _execute_tool(
        tool_name: str, arguments: dict[str, object], context, signal
    ):
        from loushang.agent.types import AgentToolResult
        from loushang.ai.types import TextPart

        return AgentToolResult(
            content=[TextPart(type="text", text=f"base:{arguments['x']}")],
            details={"value": arguments["x"]},
        )

    class _Loader(DefaultResourceLoader):
        def discover_resources(self, cwd):
            bundle = ResourceBundle(
                cwd=standalone_workspace,
                extensions=[
                    ExtensionDescriptor(
                        name="conflict",
                        source_path=extension_file.parent,
                        entry_path=extension_file,
                    )
                ],
            )
            self._bundle = bundle
            return bundle

    manager = asyncio.run(
        SessionManager.new(
            session_dir=standalone_workspace / "sessions",
            cwd=str(standalone_workspace),
            persist=False,
        )
    )
    services = create_services(
        resource_loader=_Loader(), system_prompt="Base system prompt."
    )
    base_tool = ToolDefinition(
        name="calc",
        label="Calc",
        description="Base tool",
        parameters={
            "type": "object",
            "properties": {"x": {"type": "integer"}},
            "required": ["x"],
            "additionalProperties": False,
        },
        execution=direct_execution(_execute_tool),
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
        tools=[base_tool],
    )

    assert session.resource_bundle.extensions
    diagnostics = session.get_last_diagnostics()
    assert any(record.code == "extension_tool_conflict" for record in diagnostics)


def test_extension_tool_contribution_projection_preserves_source_info(tmp_path) -> None:
    from loushang.harness.bootstrap import project_extension_tool_contributions
    from loushang.harness.extensions.agent import ExtensionRunner, LoadedExtension
    from loushang.harness.tools.workspace import ToolDefinition

    async def _execute_tool(
        tool_name: str, arguments: dict[str, object], context, signal
    ):
        del tool_name, arguments, context, signal
        return {"ok": True}

    tool = ToolDefinition(
        name="ext_review",
        label="Review",
        description="Extension review tool",
        parameters={"type": "object", "properties": {}, "required": []},
        execution=direct_execution(_execute_tool),
    )
    extension = LoadedExtension(
        name="review-pack",
        source_path=tmp_path / "extensions" / "review",
        entry_path=tmp_path / "extensions" / "review" / "extension.py",
        tool_definitions=[tool],
    )
    runner = ExtensionRunner([extension])

    contributions = project_extension_tool_contributions(
        runner,
        list_tool_definitions=lambda runtime: runtime.list_tool_definitions(),
        get_tool_source_info=lambda runtime, name: runtime.get_tool_source_info(name),
    )

    assert [contribution.definition.name for contribution in contributions] == [
        "ext_review"
    ]
    assert contributions[0].enabled is True
    assert contributions[0].source_info == runner.get_tool_source_info("ext_review")
    assert contributions[0].metadata == {
        "kind": "extension_tool",
        "extension_tool": "ext_review",
    }


def test_register_extension_tools_uses_harness_resolver_for_dry_run_conflicts(
    tmp_path,
) -> None:
    from loushang.harness.bootstrap import register_resource_extension_tools
    from loushang.harness.resources.types import ResourceBundle
    from loushang.harness.tools.contribution import resolve_tool_contributions
    from loushang.harness.tools.workspace import ToolDefinition
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    async def _execute_tool(
        tool_name: str, arguments: dict[str, object], context, signal
    ):
        del tool_name, arguments, context, signal
        return {"ok": True}

    base_tool = ToolDefinition(
        name="calc",
        label="Calc",
        description="Base calc",
        parameters={"type": "object", "properties": {}, "required": []},
        execution=direct_execution(_execute_tool),
    )
    extension_tool = ToolDefinition(
        name="calc",
        label="Extension Calc",
        description="Extension calc",
        parameters={"type": "object", "properties": {}, "required": []},
        execution=direct_execution(_execute_tool),
    )
    registry = ToolRegistry()
    registry.register_tool(base_tool, source_info={"source": "base"})

    class ExtensionRunner:
        def list_tool_definitions(self):
            return [extension_tool]

        def get_tool_source_info(self, name: str):
            return {"source": "extension", "name": name}

    calls: list[tuple[str, ...]] = []

    def spy_resolver(contributions, **kwargs):
        contribution_tuple = tuple(contributions)
        calls.append(
            tuple(contribution.definition.name for contribution in contribution_tuple)
        )
        return resolve_tool_contributions(contribution_tuple, **kwargs)

    runner = ExtensionRunner()
    bundle, resolved_registry, diagnostics = register_resource_extension_tools(
        extension_runtime=runner,
        resource_bundle=ResourceBundle(cwd=tmp_path),
        tool_registry=registry,
        list_tool_definitions=lambda runtime: runtime.list_tool_definitions(),
        get_tool_source_info=lambda runtime, name: runtime.get_tool_source_info(name),
        resolve_contributions=spy_resolver,
    )

    assert calls == [("calc", "calc")]
    assert resolved_registry is registry
    assert [definition.name for definition in registry.list_definitions()] == ["calc"]
    assert [diagnostic.code for diagnostic in diagnostics] == [
        "extension_tool_conflict"
    ]
    assert [diagnostic.code for diagnostic in bundle.diagnostics] == [
        "extension_tool_conflict"
    ]


def test_register_extension_tools_registers_resolver_output_only(
    tmp_path,
) -> None:
    from loushang.harness.bootstrap import register_resource_extension_tools
    from loushang.harness.resources.types import ResourceBundle
    from loushang.harness.tools.contribution import ToolResolutionResult
    from loushang.harness.tools.workspace import ToolDefinition
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    async def _execute_tool(
        tool_name: str, arguments: dict[str, object], context, signal
    ):
        del tool_name, arguments, context, signal
        return {"ok": True}

    extension_tool = ToolDefinition(
        name="ext_calc",
        label="Extension Calc",
        description="Extension calc",
        parameters={"type": "object", "properties": {}, "required": []},
        execution=direct_execution(_execute_tool),
    )
    registry = ToolRegistry()

    class ExtensionRunner:
        def list_tool_definitions(self):
            return [extension_tool]

        def get_tool_source_info(self, name: str):
            return {"source": "extension", "name": name}

    def empty_resolver(contributions, **kwargs):
        del contributions, kwargs
        return ToolResolutionResult(contributions=(), definitions=())

    runner = ExtensionRunner()
    _bundle, resolved_registry, diagnostics = register_resource_extension_tools(
        extension_runtime=runner,
        resource_bundle=ResourceBundle(cwd=tmp_path),
        tool_registry=registry,
        list_tool_definitions=lambda runtime: runtime.list_tool_definitions(),
        get_tool_source_info=lambda runtime, name: runtime.get_tool_source_info(name),
        resolve_contributions=empty_resolver,
    )

    assert diagnostics == []
    assert resolved_registry is registry
    assert registry.list_definitions() == []


def test_register_extension_tools_preserves_resolver_source_info(tmp_path) -> None:
    from loushang.harness.bootstrap import register_resource_extension_tools
    from loushang.harness.resources.types import ResourceBundle
    from loushang.harness.tools.workspace import ToolDefinition
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    async def _execute_tool(
        tool_name: str, arguments: dict[str, object], context, signal
    ):
        del tool_name, arguments, context, signal
        return {"ok": True}

    extension_tool = ToolDefinition(
        name="ext_calc",
        label="Extension Calc",
        description="Extension calc",
        parameters={"type": "object", "properties": {}, "required": []},
        execution=direct_execution(_execute_tool),
    )
    source_info = {"source": "extension", "path": str(tmp_path / "extension.py")}

    class ExtensionRunner:
        def list_tool_definitions(self):
            return [extension_tool]

        def get_tool_source_info(self, name: str):
            del name
            return source_info

    runner = ExtensionRunner()
    _bundle, registry, diagnostics = register_resource_extension_tools(
        extension_runtime=runner,
        resource_bundle=ResourceBundle(cwd=tmp_path),
        tool_registry=ToolRegistry(),
        list_tool_definitions=lambda runtime: runtime.list_tool_definitions(),
        get_tool_source_info=lambda runtime, name: runtime.get_tool_source_info(name),
    )

    assert diagnostics == []
    assert registry is not None
    assert [definition.name for definition in registry.list_definitions()] == [
        "ext_calc"
    ]
    assert registry.get_source_info("ext_calc") == source_info


def test_create_agent_session_passes_compaction_settings_to_session(
    tmp_path, monkeypatch
) -> None:
    import asyncio

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import CompactionSettings
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.transcript import CompactionResult

    services = create_services()
    services.settings_manager.update_settings(
        compaction=CompactionSettings(
            enabled=True, reserve_tokens=8192, keep_recent_tokens=1
        )
    )

    manager = asyncio.run(
        SessionManager.new(session_dir=tmp_path, cwd=str(tmp_path), persist=False)
    )
    asyncio.run(
        manager.append_message(
            UserMessage(
                role="user",
                content=[
                    TextPart(type="text", text="older context that should be compacted")
                ],
                timestamp=0.0,
            )
        )
    )
    assistant_id = asyncio.run(
        manager.append_message(_assistant_message("recent reply"))
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    assert session.agent.call_options.pairing_mode == "repair"

    async def _fake_compact(**kwargs):
        preparation = kwargs["preparation"]
        assert preparation.first_kept_entry_id == assistant_id
        return CompactionResult(
            summary="condensed summary",
            first_kept_entry_id=assistant_id,
            tokens_before=preparation.tokens_before,
        )

    monkeypatch.setattr(
        "loushang.harness.transcript.summarization.TranscriptSummaryRuntime.compact",
        lambda _runtime, *args, **options: _fake_compact(*args, **options),
    )

    async def scenario() -> None:
        try:
            result = await session.compact()
            assert result.first_kept_entry_id == assistant_id
        finally:
            await session.dispose()

    asyncio.run(scenario())


def test_create_agent_session_passes_control_thinking_settings(tmp_path) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, RetrySettings, SettingsManager
    from loushang.coding.session.manager import SessionManager

    services = create_services(
        settings_manager=SettingsManager(
            ControlConfig(
                thinking_budgets={"low": 1024, "high": 4096},
                retry=RetrySettings(provider_max_retry_delay_ms=1234),
            )
        )
    )
    manager = asyncio.run(
        SessionManager.new(session_dir=tmp_path, cwd=str(tmp_path), persist=False)
    )

    session = create_agent_session(
        session_manager=manager, model=_model(), services=services
    )

    assert session.agent.thinking_budgets == {"low": 1024, "high": 4096}
    assert session.agent.max_retry_delay_ms == 1234


def test_create_agent_session_applies_enabled_models_as_scoped_models(tmp_path) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager

    first = _model()
    second = Model(
        id="alt-model",
        name="Alt",
        provider="alt",
        endpoint="responses",
        capabilities=Capabilities(
            reasoning=True,
            input=("text",),
            context_window=64000,
            max_tokens=2048,
        ),
    )
    ai_registry = _ai_model_registry(first, second)
    services = create_services(
        ai_model_registry=ai_registry,
        settings_manager=SettingsManager(
            ControlConfig(
                enabled_models=("faux-model:low", "alt-model:high", "missing")
            )
        ),
    )
    manager = asyncio.run(
        SessionManager.new(session_dir=tmp_path, cwd=str(tmp_path), persist=False)
    )

    session = create_agent_session(
        session_manager=manager, model=first, services=services
    )

    assert session.scoped_models == [
        {
            "model": {
                "provider": "faux",
                "endpoint_id": "anthropic-messages",
                "model_id": "faux-model",
            },
            "thinkingLevel": "low",
        },
        {
            "model": {
                "provider": "alt",
                "endpoint_id": "responses",
                "model_id": "alt-model",
            },
            "thinkingLevel": "high",
        },
    ]


def test_create_agent_session_ignores_legacy_loader_discovery_diagnostics(
    tmp_path,
) -> None:
    from pathlib import Path

    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.resources.runtime import (
        CodingResourceLoader as DefaultResourceLoader,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.diagnostics.types import DiagnosticDraft
    from loushang.harness.resources.types import ResourceBundle

    class _Loader(DefaultResourceLoader):
        def discover_resources(self, cwd):
            bundle = ResourceBundle(
                cwd=Path(cwd),
                diagnostics=[
                    DiagnosticDraft(
                        code="duplicate_prompt",
                        message="Duplicate prompt ignored.",
                        source_path=Path("/tmp/project/prompts/review.md"),
                    )
                ],
            )
            self._bundle = bundle
            return bundle

    services = create_services(resource_loader=_Loader())
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )

    create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    diagnostics = services.diagnostics_service.get_diagnostics(
        phase="resource_loading", source="loader"
    )

    assert diagnostics == []


@pytest.mark.usefixtures("legacy_coding_route")
def test_create_agent_session_records_startup_package_root_diagnostics(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.resources.catalog import (
        CodingResourceCatalogAdmissionError,
    )
    from loushang.coding.session.manager import SessionManager

    project_root = tmp_path / "project"
    missing_package_root = tmp_path / "missing-package"
    project_root.mkdir()

    settings_path = tmp_path / "settings.json"
    settings_path.write_text(
        f'{{"package_roots": ["{missing_package_root}"]}}',
        encoding="utf-8",
    )
    services = create_services(
        settings_manager=SettingsManager(global_settings_path=settings_path)
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(project_root), persist=False
        )
    )

    with pytest.raises(CodingResourceCatalogAdmissionError) as captured:
        create_agent_session(
            session_manager=manager,
            services=services,
            model=_model(),
        )

    assert "package_discovery_diagnostics" in captured.value.reasons
    assert "unverified_package_sources" in captured.value.reasons

    diagnostics = services.diagnostics_service.get_diagnostics(
        phase="startup",
        source="bootstrap",
        code="package_root_unavailable",
    )

    assert [record.code for record in diagnostics] == ["package_root_unavailable"]
    assert diagnostics[0].type == "warning"
    assert diagnostics[0].session_id == manager.get_header().conversation_id
    assert diagnostics[0].details == {
        "check": "package_root",
        "ok": False,
        "package_root": str(missing_package_root),
    }


def test_create_agent_session_records_executable_source_identity_diagnostic(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.session.manager import SessionManager

    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )
    services = create_services()

    create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    diagnostics = services.diagnostics_service.get_diagnostics(
        phase="startup",
        source="bootstrap",
        code="executable_source_identity",
    )

    assert len(diagnostics) == 1
    assert diagnostics[0].type == "info"
    assert diagnostics[0].session_id == manager.get_header().conversation_id
    assert diagnostics[0].source_path is not None
    assert diagnostics[0].details["check"] == "executable_source_identity"
    assert diagnostics[0].details["ok"] is True
    assert diagnostics[0].details["cwd"] == str(tmp_path)
    assert isinstance(diagnostics[0].details["python_executable"], str)
    assert isinstance(diagnostics[0].details["loushang_module_file"], str)
    assert isinstance(diagnostics[0].details["coding_module_file"], str)


@pytest.mark.usefixtures("legacy_coding_route")
def test_create_agent_session_fails_closed_and_records_lockfile_diagnostics(
    tmp_path,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.resources.runtime import (
        CodingPackageMaterializer as PackageMaterializer,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.resources.plugins.manifest import PluginManifestError

    lockfile = tmp_path / "package-lock.json"
    lockfile.write_text("not json", encoding="utf-8")
    materializer = PackageMaterializer(
        install_root=tmp_path / "packages", lockfile_path=lockfile
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
    )
    services = create_services()

    with pytest.raises(PluginManifestError) as caught:
        create_agent_session(
            session_manager=manager,
            services=services,
            model=_model(),
            package_materializer=materializer,
        )

    assert caught.value.code == "plugin_binding_lock_invalid"

    diagnostics = services.diagnostics_service.get_diagnostics(
        phase="startup",
        source="bootstrap",
        code="package_lockfile_unreadable",
    )

    assert len(diagnostics) == 1
    assert diagnostics[0].type == "warning"
    assert diagnostics[0].source_path == lockfile
    assert diagnostics[0].occurrence_count == 1


@pytest.mark.usefixtures("legacy_coding_route")
def test_create_agent_session_records_invalid_plugin_source_and_continues(
    standalone_workspace,
) -> None:
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.coding.session.manager import SessionManager

    project_root = standalone_workspace / "project"
    invalid_plugin = standalone_workspace / "invalid-plugin"
    prompts_dir = project_root / "prompts"
    prompts_dir.mkdir(parents=True)
    (prompts_dir / "valid.md").write_text("Valid project prompt", encoding="utf-8")

    settings_path = standalone_workspace / "settings.json"
    settings_path.write_text(
        (f'{{"plugin_sources": ["{invalid_plugin}"]}}'),
        encoding="utf-8",
    )
    services = create_services(
        settings_manager=SettingsManager(global_settings_path=settings_path)
    )
    manager = asyncio.run(
        SessionManager.new(
            session_dir=standalone_workspace / "sessions",
            cwd=str(project_root),
            persist=False,
        )
    )

    session = create_agent_session(
        session_manager=manager,
        services=services,
        model=_model(),
    )

    diagnostics = [
        record
        for record in services.diagnostics_service.get_diagnostics(
            phase="startup", source="package"
        )
        if record.code == "plugin_source_unresolved"
    ]

    assert "Valid project prompt" in session.agent.system_prompt
    assert len(diagnostics) == 1
    assert diagnostics[0].type == "warning"
    assert diagnostics[0].source_path == invalid_plugin
    assert diagnostics[0].details == {"plugin_source": str(invalid_plugin)}


@pytest.mark.usefixtures("legacy_coding_route")
@pytest.mark.parametrize(
    "failure", [None, "selected_packages", "evidence", "constructor", "retired_input"],
)
def test_catalog_session_handoff_orders_evidence_before_session_and_releases_startup(
    tmp_path, monkeypatch, failure
):
    from loushang.coding.composition import bootstrap
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductCatalogSelection,
    )
    from loushang.harness.session.bootstrap_construction import SessionStartupCustody

    trace = []
    startup_roots = []
    selected_packages = SessionStartupCustody.selected_base_packages
    session_arguments = SessionStartupCustody.session_arguments
    capture_capabilities = ProductCatalogSelection.capture_capabilities_without_base
    init_session = bootstrap.AgentSession.__init__

    def read_selected_packages(self):
        assert self.base_assembly is not None
        root = self.base_assembly.management_lease.lifecycle.layout.root
        assert root.is_dir()
        startup_roots.append(root)
        trace.append("selected packages")
        if failure == "selected_packages":
            raise RuntimeError("injected selected packages failure")
        return selected_packages(self)

    def prepare_arguments(self, **kwargs):
        trace.append("workspace arguments")
        return session_arguments(self, **kwargs)

    def capture(self, **kwargs):
        trace.append("package evidence")
        if failure == "evidence":
            raise RuntimeError("injected package evidence failure")
        return capture_capabilities(self, **kwargs)

    def initialize(self, **kwargs):
        trace.append("session constructor")
        if failure == "constructor":
            raise RuntimeError("injected session constructor failure")
        if failure == "retired_input":
            kwargs["coding_product_desired_selections"] = (object(),)
        return init_session(self, **kwargs)

    monkeypatch.setattr(SessionStartupCustody, "selected_base_packages", read_selected_packages)
    monkeypatch.setattr(SessionStartupCustody, "session_arguments", prepare_arguments)
    monkeypatch.setattr(ProductCatalogSelection, "capture_capabilities_without_base", capture)
    monkeypatch.setattr(bootstrap.AgentSession, "__init__", initialize)

    async def scenario():
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
        services = bootstrap.create_services(
            settings_manager=SettingsManager(
                ControlConfig(capabilities={"coding.lsp": "disabled", "coding.arch": "disabled"})
            ),
        )
        active_leases = set(plugin_startup_runtime._PROCESS_STARTUP_LEASES)
        if failure is None:
            session = bootstrap.create_agent_session(
                session_manager=manager, model=_model(), services=services,
            )
            await session.dispose()
        else:
            error_type, message = (
                (TypeError, "unexpected keyword argument.*coding_product_desired_selections")
                if failure == "retired_input"
                else (RuntimeError, "injected .* failure")
            )
            with pytest.raises(error_type, match=message):
                bootstrap.create_agent_session(
                    session_manager=manager, model=_model(), services=services,
                )
        assert set(plugin_startup_runtime._PROCESS_STARTUP_LEASES) == active_leases

    asyncio.run(scenario())
    [startup_root] = startup_roots
    assert not startup_root.exists()
    expected = ["selected packages"]
    if failure != "selected_packages":
        expected.extend(("workspace arguments", "package evidence"))
        if failure != "evidence":
            expected.append("session constructor")
    assert trace == expected
