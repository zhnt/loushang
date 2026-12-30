from __future__ import annotations

from pathlib import Path

from loushang.harness.resource_catalog.components import (
    RESOURCE_CATALOG_ENGINE_COMPONENT_KIND,
    RESOURCE_CATALOG_ENGINE_DEFINITION,
    RESOURCE_SOURCE_COMPONENT_KIND,
    RESOURCE_SOURCE_DEFINITION,
)
from tests.architecture._source_imports import imported_modules as _imported_modules

RESOURCE_ROOT = Path("src/loushang/harness/resources")
ORCHESTRATION_ROOT = Path("src/loushang/harness/resource_catalog")
COMPONENTS_PATH = ORCHESTRATION_ROOT / "components.py"
NATIVE_SOURCE_PATH = RESOURCE_ROOT / "_catalog_native_source.py"
SHADOW_RUNNER_PATH = ORCHESTRATION_ROOT / "shadow.py"
PREPARED_GENERATION_PATH = ORCHESTRATION_ROOT / "generation.py"
JOINT_GENERATION_PATH = ORCHESTRATION_ROOT / "joint_generation.py"
PRODUCT_INPUTS_PATH = ORCHESTRATION_ROOT / "product_inputs.py"
SESSION_BOOTSTRAP_PATH = ORCHESTRATION_ROOT / "session_bootstrap.py"
BOOTSTRAP_PROJECTION_PATH = ORCHESTRATION_ROOT / "bootstrap_projection.py"
AGENT_PRODUCT_SESSION_PATH = Path("src/loushang/harness/session/agent_product.py")
SESSION_BOOTSTRAP_CONSTRUCTION_PATH = Path(
    "src/loushang/harness/session/bootstrap_construction.py"
)
PRODUCT_COMPOSITION_ASSEMBLY_PATH = Path(
    "src/loushang/harness/session/product_composition_assembly.py"
)
COMPOSITION_COMPONENTS = PRODUCT_COMPOSITION_ASSEMBLY_PATH.parent / "_product_composition"
STARTUP_COMPONENTS = SESSION_BOOTSTRAP_CONSTRUCTION_PATH.parent / "_startup"
CONSTRUCTION_INPUTS_PATH = COMPOSITION_COMPONENTS / "inputs.py"
EXTENSION_RESOURCE_SOURCE_PATH = RESOURCE_ROOT / "_catalog_extension_source.py"
EXTENSION_RESOURCE_RUNTIME_PATH = Path("src/loushang/harness/extensions/resources.py")
CODING_SHADOW_ADAPTER_PATH = Path('src/loushang/coding/resources/catalog.py')
CODING_BOOTSTRAP_PATH = Path('src/loushang/coding/composition/bootstrap.py')
CODING_PRODUCT_PREVIEW_PATH = Path("src/loushang/coding/package/product_preview.py")
CATALOG_LOADER_INPUTS_PATH = ORCHESTRATION_ROOT / "_loader_inputs.py"
CODING_BASE_PRODUCT_COMPOSITION_PATH = Path(
    'src/loushang/coding/composition/base_product.py'
)
CODING_EXTERNAL_DATA_PRODUCT_COMPOSITION_PATH = Path(
    'src/loushang/coding/composition/external_data.py'
)
CODING_PRODUCT_CAPABILITY_COMPOSITION_PATH = Path(
    'src/loushang/coding/composition/product_capability_plugins.py'
)
CODING_BASE_PLUGIN_PATH = Path('src/loushang/coding/composition/base_plugin.py')
CODING_CAPABILITY_PLUGIN_COMPOSITION_PATH = Path(
    'src/loushang/coding/composition/capability_plugins.py'
)


def test_rcp2_first_party_definitions_are_owned_narrow_component_seams() -> None:
    assert RESOURCE_CATALOG_ENGINE_COMPONENT_KIND == "resource.catalog_engine"
    assert RESOURCE_SOURCE_COMPONENT_KIND == "resource.source"
    assert RESOURCE_CATALOG_ENGINE_DEFINITION.capability_id == "harness.resources"
    assert RESOURCE_SOURCE_DEFINITION.capability_id == "harness.resources"
    assert RESOURCE_CATALOG_ENGINE_DEFINITION.owner_id == "harness"
    assert RESOURCE_SOURCE_DEFINITION.owner_id == "harness"
    assert RESOURCE_CATALOG_ENGINE_DEFINITION.compatible_bundle_contract.minimum == 1
    assert RESOURCE_CATALOG_ENGINE_DEFINITION.compatible_bundle_contract.maximum == 2
    assert RESOURCE_SOURCE_DEFINITION.compatible_bundle_contract.minimum == 1
    assert RESOURCE_SOURCE_DEFINITION.compatible_bundle_contract.maximum == 2
    assert RESOURCE_CATALOG_ENGINE_DEFINITION.service_references == ()
    assert RESOURCE_SOURCE_DEFINITION.service_references == ()


def test_rcp2_native_source_has_no_loader_resolution_plugin_network_or_mcp_route() -> (
    None
):
    imports = _imported_modules(NATIVE_SOURCE_PATH)

    assert not imports & {
        "httpx",
        "requests",
        "socket",
        "urllib",
        "loushang.harness.capabilities.graph",
        "loushang.harness.resources.loader",
        "loushang.harness.resources._loader_discovery",
        "loushang.harness.resources._loader_discovery_context",
        "loushang.harness.resources._loader_discovery_filesystem",
        "loushang.harness.resources._loader_pipeline",
        "loushang.harness.resources._loader_resolution",
        "loushang.harness.resources.plugins.manager",
        "loushang.harness.resources.plugins.registry",
    }
    assert all("mcp" not in name.lower() for name in imports)


def test_rcp2_replaceable_payloads_do_not_create_graph_registry_or_nested_host() -> (
    None
):
    payload_imports = _imported_modules(COMPONENTS_PATH) | _imported_modules(
        NATIVE_SOURCE_PATH
    )

    assert not {
        name
        for name in payload_imports
        if name.endswith("component_host")
        or name.endswith("component_runtime")
        or ".graph" in name
        or name.endswith(".registry")
    }
    assert "loushang.harness.capabilities.component_runtime" in _imported_modules(
        SHADOW_RUNNER_PATH
    )


def test_rcp2_catalog_engine_component_has_no_ambient_io_dependency() -> None:
    imports = _imported_modules(COMPONENTS_PATH)

    assert not imports & {
        "os",
        "pathlib",
        "subprocess",
        "time",
        "loushang.harness.resources.loader",
        "loushang.harness.resources._loader_pipeline",
    }


def test_rcp2_shadow_runner_is_private_and_has_no_production_importer() -> None:
    private_paths = {
        COMPONENTS_PATH,
        NATIVE_SOURCE_PATH,
        SHADOW_RUNNER_PATH,
        PREPARED_GENERATION_PATH,
        JOINT_GENERATION_PATH,
        PRODUCT_INPUTS_PATH,
        SESSION_BOOTSTRAP_PATH,
        BOOTSTRAP_PROJECTION_PATH,
        RESOURCE_ROOT / "_catalog_engine.py",
        RESOURCE_ROOT / "_catalog_records.py",
        RESOURCE_ROOT / "_catalog_shadow.py",
    }
    production_paths = set(Path("src/loushang").rglob("*.py")) - private_paths

    forbidden_importers = set()
    for path in production_paths:
        allowed = set()
        if path in {
            AGENT_PRODUCT_SESSION_PATH,
            CONSTRUCTION_INPUTS_PATH,
            SESSION_BOOTSTRAP_CONSTRUCTION_PATH,
            Path("src/loushang/harness/session/session_graph_lifecycle.py"),
        }:
            allowed.add("loushang.harness.resource_catalog.session_bootstrap")
        if path in {
            CODING_SHADOW_ADAPTER_PATH,
            SESSION_BOOTSTRAP_CONSTRUCTION_PATH,
        }:
            allowed.add("loushang.harness.resource_catalog.product_inputs")
        if path == CODING_SHADOW_ADAPTER_PATH:
            # KD009 §12: the product reaches the receipt through the Catalog contract.
            allowed.add("loushang.harness.resource_catalog.catalog_inputs")
        if path == ORCHESTRATION_ROOT / "catalog_inputs.py":
            allowed.add("loushang.harness.resource_catalog._loader_inputs")
        if path == SESSION_BOOTSTRAP_CONSTRUCTION_PATH:
            # Startup uses the loader's source policy type during Catalog admission.
            allowed.add("loushang.harness.resource_catalog._loader_inputs")
        if path in {
            CODING_PRODUCT_PREVIEW_PATH,
            CODING_SHADOW_ADAPTER_PATH,
            SESSION_BOOTSTRAP_CONSTRUCTION_PATH,
            STARTUP_COMPONENTS / "publication.py",
            STARTUP_COMPONENTS / "inputs.py",
            CATALOG_LOADER_INPUTS_PATH,
        }:
            allowed.add("loushang.harness.resource_catalog.bootstrap_projection")
        if path == CATALOG_LOADER_INPUTS_PATH:
            allowed.update(
                {
                    "loushang.harness.resource_catalog.product_inputs",
                    "loushang.harness.resource_catalog.product_snapshot_source",
                }
            )
        if path in {
            CODING_BASE_PRODUCT_COMPOSITION_PATH,
            CODING_EXTERNAL_DATA_PRODUCT_COMPOSITION_PATH,
            CODING_SHADOW_ADAPTER_PATH,
            CODING_BOOTSTRAP_PATH,
            COMPOSITION_COMPONENTS / "base_plugin.py",
            COMPOSITION_COMPONENTS / "data.py",
        }:
            allowed.add("loushang.harness.resource_catalog.product_snapshot_source")
        restricted = {
            imported
            for imported in _imported_modules(path)
            if imported.startswith("loushang.harness.resource_catalog")
            or imported == "loushang.harness.resources._catalog_native_source"
        }
        if restricted - allowed:
            forbidden_importers.add(path)
    assert not forbidden_importers
    assert "_catalog" not in (RESOURCE_ROOT / "__init__.py").read_text(encoding="utf-8")


def test_rcp4_prepared_generation_is_the_only_shadow_to_provider_bridge() -> None:
    production_paths = set(Path("src/loushang").rglob("*.py")) - {
        PREPARED_GENERATION_PATH,
    }

    assert PREPARED_GENERATION_PATH.is_file()
    assert not {
        path
        for path in production_paths
        if "loushang.harness.resource_catalog.shadow" in _imported_modules(path)
    }


def test_rcp4_extension_snapshot_has_one_non_publishing_runtime_bridge() -> None:
    production_paths = set(Path("src/loushang").rglob("*.py")) - {
        EXTENSION_RESOURCE_SOURCE_PATH,
        EXTENSION_RESOURCE_RUNTIME_PATH,
    }

    assert EXTENSION_RESOURCE_SOURCE_PATH.is_file()
    assert EXTENSION_RESOURCE_RUNTIME_PATH.is_file()
    assert "loushang.harness.resources._catalog_extension_source" in _imported_modules(
        EXTENSION_RESOURCE_RUNTIME_PATH
    )
    assert not {
        path
        for path in production_paths
        if (
            "loushang.harness.resources._catalog_extension_source"
            in _imported_modules(path)
        )
    }
    runtime_source = EXTENSION_RESOURCE_RUNTIME_PATH.read_text(encoding="utf-8")
    assert "prepare_catalog_inputs_async" in runtime_source
    assert "_defensive_bundle" in runtime_source


def test_rcp4_joint_generation_has_one_private_session_bootstrap_adapter() -> None:
    production_paths = set(Path("src/loushang").rglob("*.py")) - {
        JOINT_GENERATION_PATH,
        SESSION_BOOTSTRAP_PATH,
    }

    assert JOINT_GENERATION_PATH.is_file()
    assert not {
        path
        for path in production_paths
        if "loushang.harness.resource_catalog.joint_generation"
        in _imported_modules(path)
    }
    assert "loushang.harness.resource_catalog.joint_generation" in _imported_modules(
        SESSION_BOOTSTRAP_PATH
    )
    session_bootstrap_importers = {
        path
        for path in production_paths
        if "loushang.harness.resource_catalog.session_bootstrap"
        in _imported_modules(path)
    }
    assert session_bootstrap_importers == {
        AGENT_PRODUCT_SESSION_PATH,
        PRODUCT_INPUTS_PATH,
        CONSTRUCTION_INPUTS_PATH,
        SESSION_BOOTSTRAP_CONSTRUCTION_PATH,
        Path("src/loushang/harness/session/session_graph_lifecycle.py"),
    }
    imports = _imported_modules(JOINT_GENERATION_PATH)
    assert "loushang.harness.extensions.runner" not in imports
    assert not {
        name
        for name in imports
        if name.startswith("loushang.harness.session") or "mcp" in name.lower()
    }
    source = JOINT_GENERATION_PATH.read_text(encoding="utf-8")
    assert "JointResourcePublication" in source
    assert "prepare_extension_resource_joint_generation" in source


def test_rcp4_product_input_adapter_is_explicit_private_and_source_narrow() -> None:
    private_paths = {
        PRODUCT_INPUTS_PATH,
        SESSION_BOOTSTRAP_PATH,
    }
    production_paths = set(Path("src/loushang").rglob("*.py")) - private_paths

    assert PRODUCT_INPUTS_PATH.is_file()
    assert {
        path
        for path in production_paths
        if "loushang.harness.resource_catalog.product_inputs" in _imported_modules(path)
    } - {CATALOG_LOADER_INPUTS_PATH} == {
        CODING_SHADOW_ADAPTER_PATH,
        SESSION_BOOTSTRAP_CONSTRUCTION_PATH,
    }
    imports = _imported_modules(PRODUCT_INPUTS_PATH)
    assert not imports & {
        "loushang.coding",
        "loushang.harness.resources.loader",
        "loushang.harness.resources._loader_pipeline",
    }
    assert imports & {
        "loushang.harness.capabilities.consumer_requirements",
        "loushang.harness.resources._catalog_package_source",
        "loushang.harness.resource_catalog.inputs",
    } == {
        "loushang.harness.capabilities.consumer_requirements",
        "loushang.harness.resources._catalog_package_source",
        "loushang.harness.resource_catalog.inputs",
    }
    assert all("mcp" not in name.lower() for name in imports)
    source = PRODUCT_INPUTS_PATH.read_text(encoding="utf-8")
    assert "construct_session" in source
    assert "close_unprepared" in source
    assert "ProductAdmittedPackageResourceSpec" in source
    assert "ProductCompositionCompilation" in source
    assert "exact-match Product composition" in source
    assert "acquire_admitted_package_resource" in source
    assert "package_resources" in source
    coding_source = CODING_SHADOW_ADAPTER_PATH.read_text(encoding="utf-8")
    assert "build_coding_initial_resource_catalog_adapter" in coding_source
    assert "_CATALOG_RECEIPTS.bind" in coding_source
    assert "_CATALOG_RECEIPTS.project" in coding_source
    assert "prepare_coding_initial_resource_catalog_adapter" not in coding_source
    bootstrap_source = CODING_BOOTSTRAP_PATH.read_text(encoding="utf-8")
    assert "resource_authority_mode" not in bootstrap_source
    assert "loushang.coding.resource_authority" not in _imported_modules(
        CODING_BOOTSTRAP_PATH
    )
    assert not Path("src/loushang/coding/resource_authority.py").exists()
    assert "enable_initial_resource_catalog_shadow" not in bootstrap_source
    assert "bind_catalog_adapter=build_coding_initial_resource_catalog_adapter" in bootstrap_source
    session_bootstrap = SESSION_BOOTSTRAP_CONSTRUCTION_PATH.read_text(encoding="utf-8")
    startup_profile = (STARTUP_COMPONENTS / "workspace.py").read_text(encoding="utf-8")
    assert "initial_resource_catalog_product_composition_assembly" in startup_profile
    assert "return self.bind_catalog_adapter(" in session_bootstrap
    assert "product_composition=composition" in session_bootstrap
    assert "initial_resource_catalog_product_composition:" not in bootstrap_source
    assert "initial_resource_catalog_package_admissions" not in bootstrap_source


def test_rcp4_plc5_product_composition_assembly_is_one_private_product_root() -> None:
    production_paths = set(Path("src/loushang").rglob("*.py")) - {
        PRODUCT_COMPOSITION_ASSEMBLY_PATH,
    }

    assert PRODUCT_COMPOSITION_ASSEMBLY_PATH.is_file()
    importers = {
        path
        for path in production_paths
        if "loushang.harness.session.product_composition_assembly"
        in _imported_modules(path)
    } - {
        Path("src/loushang/coding/package/product_worker_session_composition.py"),
        # The fenced capability binding no longer re-exports the plan seed.
        CODING_PRODUCT_CAPABILITY_COMPOSITION_PATH,
    }
    common_importers = {
        CODING_BASE_PLUGIN_PATH,
        CODING_CAPABILITY_PLUGIN_COMPOSITION_PATH,
        CODING_BASE_PRODUCT_COMPOSITION_PATH,
        CODING_SHADOW_ADAPTER_PATH,
        # Resume types its staged base Session using the same prepared input.
        Path("src/loushang/harness/session/_resume_continuation.py"),
        Path("src/loushang/harness/session/agent_product.py"),
        Path("src/loushang/harness/session/bootstrap_construction.py"),
        STARTUP_COMPONENTS / "publication.py",
        Path("src/loushang/harness/session/plugin_lifecycle/_composition_cleanup.py"),
    }
    tool_owner_binding = Path("src/loushang/harness/session/tool_owner_binding.py")
    assert importers == common_importers | {tool_owner_binding}
    # Follow the same admission and activation logic at its current definitions.
    sources = (
        PRODUCT_COMPOSITION_ASSEMBLY_PATH,
        COMPOSITION_COMPONENTS / "contributions.py",
        COMPOSITION_COMPONENTS / "providers.py",
    )
    imports = set().union(*(_imported_modules(path) for path in sources))
    assert not imports & {
        "time",
        "loushang.coding",
        "loushang.harness.resources.loader",
        "loushang.harness.resources._loader_pipeline",
        "loushang.harness.resource_catalog",
    }
    assert imports & {
        "loushang.harness.capabilities.consumer_requirements",
        "loushang.harness.capabilities.contribution_admission",
        "loushang.harness.capabilities.provider_admission",
        "loushang.harness.capabilities.provider_selection",
        "loushang.harness.plugin_authoring.contribution_admission",
        "loushang.harness.plugin_authoring.provider_admission",
        "loushang.harness.resources.plugins.selection",
        "loushang.harness.session.capability_composition_inputs",
    } == {
        "loushang.harness.capabilities.consumer_requirements",
        "loushang.harness.capabilities.contribution_admission",
        "loushang.harness.capabilities.provider_admission",
        "loushang.harness.capabilities.provider_selection",
        "loushang.harness.plugin_authoring.contribution_admission",
        "loushang.harness.plugin_authoring.provider_admission",
        "loushang.harness.resources.plugins.selection",
        "loushang.harness.session.capability_composition_inputs",
    }
    # A73: the existing ComponentHost owns explicit activation approval.
    # This optional dependency does not admit Product-side approval machinery.
    assert not imports & {
        "loushang.harness.approval.plugin_activation",
    }
    assert all("mcp" not in name.lower() for name in imports)
    source = "\n".join(path.read_text(encoding="utf-8") for path in sources)
    assert "PluginSelection" in source
    assert "prepare_owner_contribution_candidate" in source
    assert "ProductCompositionCompiler" in source
    assert "product_contribution_owner_missing" in source
    assert "product_contribution_owner_extra" in source
    assert "prepare_capability_provider_candidate" in source
    assert "ProductCapabilityProviderResolver" in source
    assert "product_provider_owner_missing" in source
    assert "product_provider_owner_extra" in source
    assert "product_provider_activation_missing" in source
    assert "product_provider_activation_extra" in source
    assert "host_capability_ids" in source
    assert "validate_session_capability_composition_closure" in source
    assert "validate_session_capability_composition_closure" in (
        AGENT_PRODUCT_SESSION_PATH.read_text(encoding="utf-8")
    )
    assert "__all__: list[str] = []" in source
    session_init_source = Path("src/loushang/harness/session/__init__.py").read_text(
        encoding="utf-8"
    )
    assert "product_composition_assembly" not in session_init_source
