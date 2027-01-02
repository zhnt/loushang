from __future__ import annotations

import asyncio
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest

from loushang.coding.arch._provider_api import (
    CODING_ARCH_ANALYSIS_FACET,
    CODING_ARCH_CAPABILITY_DEFINITION,
    CODING_ARCH_DIAGNOSTICS_FACET,
    CODING_ARCH_TOOL_RUNTIME_FACET,
    CODING_ARCH_TOOL_RUNTIME_REQUIREMENT,
    CODING_ARCH_WORKSPACE_REQUIREMENT,
    CodingArchPluginConfigError,
    CodingArchPluginConfigV1,
    CodingArchToolRuntimeCapabilityConsumer,
    coding_arch_capability_provider,
    create_coding_arch_provider,
    dispose_coding_arch_provider,
)
from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
from loushang.harness.capabilities.import_graph_provider import (
    bind_import_graph_provider_bundle,
    dispose_import_graph_provider_bundle,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleValue,
    CapabilityDependencyBinding,
    CapabilityFacetBinding,
    CapabilityProviderContext,
    CapabilityRegistrationCollector,
)
from loushang.harness.plugin_authoring.capability_provider import (
    PLUGIN_PROVIDER_SELECTION_RULE,
)
from loushang.harness.runtime.bindings import RuntimeBindingState
from loushang.harness.runtime.registration import RegistrationOwner, RegistrationScope


class _WorkspaceRead:
    def exists(self, _path: Path) -> bool:
        return True

    def is_file(self, path: Path) -> bool:
        return path.is_file()

    def read_bytes(self, path: Path) -> bytes:
        return path.read_bytes()


class _WorkspaceList:
    def exists(self, _path: Path) -> bool:
        return True

    def is_dir(self, path: Path) -> bool:
        return path.is_dir()

    def iterdir(self, path: Path):
        return path.iterdir()


class _WorkspaceSearch:
    def exists(self, _path: Path) -> bool:
        return True

    def is_file(self, path: Path) -> bool:
        return path.is_file()

    def is_dir(self, path: Path) -> bool:
        return path.is_dir()

    def read_text(self, path: Path, *, newline: str | None = None) -> str:
        del newline
        return path.read_text(encoding="utf-8")

    def walk_files(self, path: Path):
        return (item for item in path.rglob("*") if item.is_file())


def _config(tmp_path: Path) -> CodingArchPluginConfigV1:
    return CodingArchPluginConfigV1.from_runtime_inputs(
        workspace_root=tmp_path / "workspace",
        private_data_root=tmp_path / "private",
        private_state_quota_bytes=4096,
    )


def _context(tmp_path: Path) -> CapabilityProviderContext:
    workspace = CapabilityBundleValue(
        (
            CapabilityFacetBinding("read", _WorkspaceRead()),
            CapabilityFacetBinding("list", _WorkspaceList()),
            CapabilityFacetBinding("search", _WorkspaceSearch()),
        )
    )
    owner = RegistrationOwner(
        owner_kind="capability",
        owner_id="coding.arch",
        runtime_id="runtime-test",
        generation=1,
    )
    return CapabilityProviderContext(
        product_id="coding",
        runtime_id="runtime-test",
        generation=1,
        registrations=CapabilityRegistrationCollector(RegistrationScope(owner)),
        dependencies=(
            CapabilityDependencyBinding(
                requirement=CODING_ARCH_WORKSPACE_REQUIREMENT,
                _value=workspace,
            ),
        ),
        binding_inputs=_config(tmp_path).to_dict(),
    )


def test_arch_provider_descriptor_matches_the_declared_capability() -> None:
    provider = coding_arch_capability_provider()

    assert provider.capability_id == CODING_ARCH_CAPABILITY_DEFINITION.capability_id
    assert provider.provider_id == "coding.arch.default"
    assert provider.facets == CODING_ARCH_CAPABILITY_DEFINITION.facets
    assert provider.requirements == (CODING_ARCH_WORKSPACE_REQUIREMENT,)
    assert provider.required_authorities == frozenset({"filesystem"})
    assert provider.source_id == "plugin:coding.arch.default"
    assert provider.selection_rule == PLUGIN_PROVIDER_SELECTION_RULE


def test_arch_plugin_config_round_trips_exact_inputs(tmp_path: Path) -> None:
    config = _config(tmp_path)

    assert CodingArchPluginConfigV1.from_mapping(config.to_dict()) == config
    assert config.workspace_root == (tmp_path / "workspace").resolve()
    assert config.private_data_root == (tmp_path / "private").resolve()


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda value: value.update({"unexpected": True}), "fields"),
        (lambda value: value.update({"configVersion": 2}), "version"),
        (lambda value: value.update({"workspaceRoot": "relative"}), "absolute"),
        (lambda value: value.update({"privateDataRoot": "relative"}), "absolute"),
        (lambda value: value.update({"privateStateSchemaVersion": 2}), "schema"),
        (lambda value: value.update({"privateStateQuotaBytes": True}), "integer"),
        (lambda value: value.update({"privateStateQuotaBytes": 0}), "range"),
    ],
)
def test_arch_plugin_config_rejects_noncanonical_values(
    tmp_path: Path,
    mutate,
    message: str,
) -> None:
    value = deepcopy(_config(tmp_path).to_dict())
    mutate(value)

    with pytest.raises(CodingArchPluginConfigError, match=message) as captured:
        CodingArchPluginConfigV1.from_mapping(value)

    assert captured.value.code == "invalid_coding_arch_plugin_configuration"


def test_arch_provider_publishes_one_shared_lazy_bundle(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "sample.py").write_text("import os\n", encoding="utf-8")

    bundle = create_coding_arch_provider(_context(tmp_path))

    assert bundle.facet_ids == (
        CODING_ARCH_ANALYSIS_FACET,
        CODING_ARCH_TOOL_RUNTIME_FACET,
        CODING_ARCH_DIAGNOSTICS_FACET,
    )
    tool_runtime = bundle.require(CODING_ARCH_TOOL_RUNTIME_FACET)
    result = asyncio.run(
        tool_runtime.inspect(workspace=workspace, root=".", query="summary")
    )
    assert result["schema_version"] == 1
    assert result["root"] == str(workspace.resolve())
    assert (tmp_path / "private" / "import-facts-v1.json").is_file()

    dispose_coding_arch_provider(bundle)

    with pytest.raises(RuntimeError, match="disposed"):
        asyncio.run(
            tool_runtime.inspect(workspace=workspace, root=".", query="summary")
        )


def test_arch_disposer_rejects_a_bundle_owned_by_another_product(tmp_path: Path) -> None:
    bundle = bind_import_graph_provider_bundle(
        replace(_context(tmp_path), product_id="other"),
        product_id="other",
        product_label="Other",
        label="Other Arch",
        workspace_requirement=CODING_ARCH_WORKSPACE_REQUIREMENT,
        read_config=CodingArchPluginConfigV1.from_mapping,
        private_writer=lambda path, data: path.write_bytes(data),
    )
    diagnostics = bundle.require(CODING_ARCH_DIAGNOSTICS_FACET)

    try:
        with pytest.raises(TypeError, match="Coding Arch Provider Bundle contains a foreign access view"):
            dispose_coding_arch_provider(bundle)
        assert diagnostics.current() == ()
    finally:
        dispose_import_graph_provider_bundle(bundle, product_id="other", label="Other Arch")


def test_arch_provider_reads_virtual_sources_only_through_workspace_facets(
    tmp_path: Path,
) -> None:
    workspace_root = (tmp_path / "virtual-workspace").resolve()
    source_path = workspace_root / "virtual.py"
    read_paths: list[Path] = []

    class VirtualRead:
        def exists(self, path: Path) -> bool:
            return path in {workspace_root, source_path}

        def is_file(self, path: Path) -> bool:
            return path == source_path

        def read_bytes(self, path: Path) -> bytes:
            read_paths.append(path)
            if path != source_path:
                raise FileNotFoundError(path)
            return b"import os\n"

    class VirtualSearch:
        def exists(self, path: Path) -> bool:
            return path == workspace_root

        def is_file(self, path: Path) -> bool:
            return path == source_path

        def is_dir(self, path: Path) -> bool:
            return path == workspace_root

        def read_text(self, path: Path, *, newline: str | None = None) -> str:
            del newline
            return VirtualRead().read_bytes(path).decode("utf-8")

        def walk_files(self, path: Path):
            assert path == workspace_root
            return (source_path,)

    workspace = CapabilityBundleValue(
        (
            CapabilityFacetBinding("read", VirtualRead()),
            CapabilityFacetBinding("list", _WorkspaceList()),
            CapabilityFacetBinding("search", VirtualSearch()),
        )
    )
    owner = RegistrationOwner(
        owner_kind="capability",
        owner_id="coding.arch",
        runtime_id="runtime-virtual",
        generation=1,
    )
    context = CapabilityProviderContext(
        product_id="coding",
        runtime_id="runtime-virtual",
        generation=1,
        registrations=CapabilityRegistrationCollector(RegistrationScope(owner)),
        dependencies=(
            CapabilityDependencyBinding(
                requirement=CODING_ARCH_WORKSPACE_REQUIREMENT,
                _value=workspace,
            ),
        ),
        binding_inputs=CodingArchPluginConfigV1.from_runtime_inputs(
            workspace_root=workspace_root,
            private_data_root=tmp_path / "private-virtual",
            private_state_quota_bytes=4096,
        ).to_dict(),
    )

    bundle = create_coding_arch_provider(context)
    result = asyncio.run(
        bundle.require(CODING_ARCH_TOOL_RUNTIME_FACET).inspect(
            workspace=workspace_root,
            root=".",
            query="summary",
        )
    )

    assert result["nodes"] == 1
    assert read_paths == [source_path]
    assert source_path.exists() is False
    dispose_coding_arch_provider(bundle)


def test_arch_provider_cancellation_stops_before_cache_publication(
    tmp_path: Path,
) -> None:
    workspace_root = (tmp_path / "cancelled-workspace").resolve()
    source_paths = (workspace_root / "first.py", workspace_root / "second.py")

    class Signal:
        aborted = False

    signal = Signal()

    class CancellingRead:
        reads = 0

        def exists(self, path: Path) -> bool:
            return path == workspace_root or path in source_paths

        def is_file(self, path: Path) -> bool:
            return path in source_paths

        def read_bytes(self, path: Path) -> bytes:
            assert path in source_paths
            self.reads += 1
            signal.aborted = True
            return b"import os\n"

    class Search:
        def exists(self, path: Path) -> bool:
            return path == workspace_root or path in source_paths

        def is_file(self, path: Path) -> bool:
            return path in source_paths

        def is_dir(self, path: Path) -> bool:
            return path == workspace_root

        def read_text(self, path: Path, *, newline: str | None = None) -> str:
            del newline
            return path.read_text(encoding="utf-8")

        def walk_files(self, path: Path):
            assert path == workspace_root
            return source_paths

    read = CancellingRead()
    workspace = CapabilityBundleValue(
        (
            CapabilityFacetBinding("read", read),
            CapabilityFacetBinding("list", _WorkspaceList()),
            CapabilityFacetBinding("search", Search()),
        )
    )
    base = _context(tmp_path)
    context = CapabilityProviderContext(
        product_id=base.product_id,
        runtime_id=base.runtime_id,
        generation=base.generation,
        registrations=base.registrations,
        dependencies=(
            CapabilityDependencyBinding(
                requirement=CODING_ARCH_WORKSPACE_REQUIREMENT,
                _value=workspace,
            ),
        ),
        binding_inputs=CodingArchPluginConfigV1.from_runtime_inputs(
            workspace_root=workspace_root,
            private_data_root=tmp_path / "cancelled-private",
            private_state_quota_bytes=4096,
        ).to_dict(),
    )
    bundle = create_coding_arch_provider(context)

    with pytest.raises(RuntimeError, match="aborted"):
        asyncio.run(
            bundle.require(CODING_ARCH_TOOL_RUNTIME_FACET).inspect(
                workspace=workspace_root,
                root=".",
                query="summary",
                signal=signal,
            )
        )

    assert read.reads == 1
    assert (tmp_path / "cancelled-private" / "import-facts-v1.json").exists() is False
    dispose_coding_arch_provider(bundle)


def test_arch_tool_consumer_captures_only_tool_runtime() -> None:
    runtime = object()
    state = RuntimeBindingState(
        CapabilityBundleValue(
            (CapabilityFacetBinding(CODING_ARCH_TOOL_RUNTIME_FACET, runtime),)
        )
    )
    consumer = CodingArchToolRuntimeCapabilityConsumer(
        CapabilityFacetSet(
            requirement=CODING_ARCH_TOOL_RUNTIME_REQUIREMENT,
            _lease=state.capture(),
        )
    )

    assert consumer.runtime is runtime
    assert consumer.facets.facet_ids == (CODING_ARCH_TOOL_RUNTIME_FACET,)

    state.invalidate()
    with pytest.raises(RuntimeError, match="stale"):
        _ = consumer.runtime


def test_arch_provider_rejects_foreign_product(tmp_path: Path) -> None:
    context = _context(tmp_path)
    foreign = CapabilityProviderContext(
        product_id="foreign",
        runtime_id=context.runtime_id,
        generation=context.generation,
        registrations=context.registrations,
        dependencies=context.dependencies,
        binding_inputs=context.binding_inputs,
    )

    with pytest.raises(ValueError, match="Coding Product"):
        create_coding_arch_provider(foreign)
