from __future__ import annotations

import ast
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Iterator
from functools import cache
from pathlib import Path

import pytest


@pytest.fixture(scope="module", autouse=True)
def _release_source_caches() -> Iterator[None]:
    """Release derived indexes before the module's full source AST cache."""
    try:
        yield
    finally:
        _tracked_call_sites.cache_clear()
        _source_trees.cache_clear()


BASELINE_PATH = Path(
    "docs/internals/architecture/harness/"
    "composition-lifecycle-authority-cla0-baseline.md"
)
PLAN_PATH = Path(
    "docs/internals/architecture/harness/composition-lifecycle-authority-plan.md"
)
README_PATH = Path("docs/internals/architecture/harness/README.md")
CATALOG_PATH = Path("docs/internals/architecture/harness/capability-catalog.md")
CATALOG_GENERATOR_PATH = Path("scripts/generate_harness_capability_catalog.py")
SOURCE_ROOT = Path("src/loushang")
EXTENSION_DECLARATION_PATH = Path("src/loushang/harness/extensions/declarations.py")
EXTENSION_PREFLIGHT_PATHS = (
    EXTENSION_DECLARATION_PATH,
    Path("src/loushang/harness/extensions/runner.py"),
    Path("src/loushang/harness/extensions/session_runtime.py"),
    Path("src/loushang/harness/session/resource_refresh.py"),
)
CLA8_FORBIDDEN_LEGACY_AUTHORITY_SYMBOLS = (
    "CapabilityCompositionRuntime",
    "bind_session_capabilities",
    "stage_coding_resource_composition_candidate",
)

REQUIRED_ROWS = {
    "AUTH": 15,
    "ENTRY": 5,
    "SLOT": 10,
    "ORDER": 6,
}

EXPECTED_CONSTRUCTION_SITES = {
    "RuntimeCapabilityGraphRuntime": {
        # ARD-010 accepted Session-owned child lifetime; parent stays sealed.
        (
            Path("src/loushang/harness/session/tool_owner_binding.py"),
            "_DeferredSessionCapabilityGeneration.prepare",
        ),
        (
            Path("src/loushang/harness/session/agent_product.py"),
            "AgentProductSession.__init__",
        ),
    },
    "RuntimeCapabilityGraphBinder": {
        (
            Path("src/loushang/harness/session/agent_product.py"),
            "AgentProductSession.__init__",
        ),
    },
    "RuntimeCapabilityGraphProjector": {
        (
            Path("src/loushang/harness/session/agent_product.py"),
            "AgentProductSession.__init__",
        ),
    },
    "RuntimeProfileBinder": {
        (
            Path("src/loushang/harness/continuity/composition.py"),
            "_bind_base_continuity_profile",
        ),
        (
            Path("src/loushang/harness/capabilities/composition_runtime.py"),
            "stage_resource_composition_candidate",
        ),
        (
            Path("src/loushang/harness/capabilities/resources_provider.py"),
            "resources_capability_provider_binding.create",
        ),
        (
            Path("src/loushang/harness/session/legacy_side_question.py"),
            "bind_legacy_side_question",
        ),
        (
            Path("src/loushang/harness/transcript/runtime_profile.py"),
            "AgentTranscriptProfileRuntime.__init__",
        ),
    },
    "StagedResourceCompositionCandidate": {
        (
            Path("src/loushang/harness/capabilities/composition_runtime.py"),
            "stage_resource_composition_candidate",
        ),
        (
            Path("src/loushang/harness/capabilities/composition_runtime.py"),
            "StagedResourceCompositionCandidate.stage_refresh_successor",
        ),
    },
}

EXPECTED_COMPOSITION_BIND_CALLERS = {
    (
        Path("src/loushang/harness/session/extension_profiles.py"),
        "prepare_session_resource_candidate",
    ),
    (
        Path("src/loushang/harness/session/extension_profiles.py"),
        "SessionExtensionProfileResolution.bind",
    ),
}
TRACKED_CALL_SYMBOLS = frozenset(
    {
        *EXPECTED_CONSTRUCTION_SITES,
        "stage_resource_composition_candidate",
        "_publish_generation",
        "resources_capability_provider_binding",
        "session_capability_provider_binding",
        "workspace_capability_provider_binding",
        "ContinuityHub",
        "StableContinuityReference",
        "_ResourceCompositionFacet",
        "_WorkspaceProcessFacet",
        "_WorkspaceToolFacet",
        "SessionSideQuestionCapabilityConsumer",
        "SessionResourceCompositionCapabilityConsumer",
        "SessionTranscriptCapabilityConsumer",
        "SessionWorkspaceProcessCapabilityConsumer",
        "SessionWorkspaceToolCapabilityConsumer",
        "ResourceActivationCapabilityConsumer",
        "ResourceCommandPackCapabilityConsumer",
        "ResourcePromptCapabilityConsumer",
        "ResourceToolPackCapabilityConsumer",
        "WorkspaceToolCapabilityConsumer",
        "WorkspaceProcessCapabilityConsumer",
    }
)
GUARDED_CONSTRUCTION_SYMBOLS = frozenset(
    {
        *EXPECTED_CONSTRUCTION_SITES,
        "stage_resource_composition_candidate",
        "resources_capability_provider_binding",
        "session_capability_provider_binding",
        "workspace_capability_provider_binding",
        "_ResourceCompositionFacet",
        "_WorkspaceProcessFacet",
        "_WorkspaceToolFacet",
        "SessionSideQuestionCapabilityConsumer",
        "SessionResourceCompositionCapabilityConsumer",
        "SessionTranscriptCapabilityConsumer",
        "SessionWorkspaceProcessCapabilityConsumer",
        "SessionWorkspaceToolCapabilityConsumer",
        "ResourceActivationCapabilityConsumer",
        "ResourceCommandPackCapabilityConsumer",
        "ResourcePromptCapabilityConsumer",
        "ResourceToolPackCapabilityConsumer",
        "WorkspaceToolCapabilityConsumer",
        "WorkspaceProcessCapabilityConsumer",
    }
)


@cache
def _source_tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


@cache
def _source_trees() -> dict[Path, ast.Module]:
    return {path: _source_tree(path) for path in SOURCE_ROOT.rglob("*.py")}


def _call_name(value: ast.expr) -> str | None:
    if isinstance(value, ast.Name):
        return value.id
    if isinstance(value, ast.Attribute):
        return value.attr
    return None


class _ScopedCallVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self._scope: list[str] = []
        self.sites: dict[str, list[str]] = {
            symbol: [] for symbol in TRACKED_CALL_SYMBOLS
        }

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._scope.append(node.name)
        self.generic_visit(node)
        self._scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._scope.append(node.name)
        self.generic_visit(node)
        self._scope.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._scope.append(node.name)
        self.generic_visit(node)
        self._scope.pop()

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self._scope.append("<lambda>")
        self.generic_visit(node)
        self._scope.pop()

    def visit_Call(self, node: ast.Call) -> None:
        symbol = _call_name(node.func)
        if symbol in self.sites:
            self.sites[symbol].append(".".join(self._scope) or "<module>")
        self.generic_visit(node)


@cache
def _tracked_call_sites() -> dict[str, Counter[tuple[Path, str]]]:
    sites: dict[str, Counter[tuple[Path, str]]] = {
        symbol: Counter() for symbol in TRACKED_CALL_SYMBOLS
    }
    for path, tree in _source_trees().items():
        visitor = _ScopedCallVisitor()
        visitor.visit(tree)
        for symbol, scopes in visitor.sites.items():
            sites[symbol].update((path, scope) for scope in scopes)
    return sites


def _construction_sites(symbol: str) -> Counter[tuple[Path, str]]:
    return _tracked_call_sites()[symbol]


def _guarded_alias_violations(
    path: Path,
    tree: ast.Module,
) -> set[tuple[Path, str, str]]:
    violations: set[tuple[Path, str, str]] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            violations.update(
                (path, "renamed_import", f"{alias.name} as {alias.asname}")
                for alias in node.names
                if alias.name in GUARDED_CONSTRUCTION_SYMBOLS
                and alias.asname not in {None, alias.name}
            )
            continue

        if isinstance(node, ast.Assign):
            value_name = _call_name(node.value)
            if value_name in GUARDED_CONSTRUCTION_SYMBOLS:
                violations.update(
                    (path, "constructor_alias", ast.unparse(target))
                    for target in node.targets
                )
            continue

        if isinstance(node, ast.AnnAssign):
            value_name = None if node.value is None else _call_name(node.value)
            if value_name in GUARDED_CONSTRUCTION_SYMBOLS:
                violations.add((path, "constructor_alias", ast.unparse(node.target)))
            continue

        if isinstance(node, ast.ClassDef) and any(
            _call_name(base) in GUARDED_CONSTRUCTION_SYMBOLS for base in node.bases
        ):
            violations.add((path, "guarded_subclass", node.name))
    return violations


def _method_node(
    path: Path,
    class_name: str,
    method_name: str,
) -> ast.FunctionDef | ast.AsyncFunctionDef:
    tree = _source_tree(path)
    class_node = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == class_name
    )
    return next(
        node
        for node in class_node.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == method_name
    )


def _function_node(
    path: Path,
    function_name: str,
) -> ast.FunctionDef | ast.AsyncFunctionDef:
    return next(
        node
        for node in _source_tree(path).body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == function_name
    )


def test_cla0_baseline_keeps_required_rows_and_test_evidence() -> None:
    text = BASELINE_PATH.read_text(encoding="utf-8")

    for prefix, count in REQUIRED_ROWS.items():
        actual = re.findall(rf"^\| ({prefix}-\d{{2}}) \|", text, re.MULTILINE)
        expected = [f"{prefix}-{index:02d}" for index in range(1, count + 1)]
        assert actual == expected

    evidence_references = sorted(
        set(re.findall(r"`(tests/[\w./-]+\.py)::(test_[\w]+)`", text))
    )
    assert evidence_references
    for raw_path, function_name in evidence_references:
        path = Path(raw_path)
        assert path.is_file(), f"missing CLA0 evidence file: {path}"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        functions = {
            node.name
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        assert function_name in functions, (
            f"missing CLA0 evidence function: {raw_path}::{function_name}"
        )


def test_cla0_baseline_is_linked_from_plan_and_harness_index() -> None:
    link = "composition-lifecycle-authority-cla0-baseline.md"
    assert link in PLAN_PATH.read_text(encoding="utf-8")
    assert link in README_PATH.read_text(encoding="utf-8")


def test_graph_and_profile_construction_sites_match_cla0_allowlist() -> None:
    alias_violations = {
        violation
        for path, tree in _source_trees().items()
        for violation in _guarded_alias_violations(path, tree)
    }
    assert alias_violations == set()

    for symbol, expected in EXPECTED_CONSTRUCTION_SITES.items():
        assert _construction_sites(symbol) == Counter(expected)


def test_cla8_legacy_peer_authority_paths_are_absent() -> None:
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(SOURCE_ROOT.rglob("*.py"))
    )

    for symbol in CLA8_FORBIDDEN_LEGACY_AUTHORITY_SYMBOLS:
        assert symbol not in source


def test_composition_binding_entrypoint_families_match_cla0_allowlist() -> None:
    assert _construction_sites("stage_resource_composition_candidate") == Counter(
        EXPECTED_COMPOSITION_BIND_CALLERS
    )


def test_cla0_ast_gate_tracks_lambda_scope_and_rejects_constructor_aliases() -> None:
    path = Path("synthetic.py")
    tree = ast.parse(
        """
from package import RuntimeProfileBinder as Binder
Alias = RuntimeCapabilityGraphRuntime

class Peer(RuntimeCapabilityGraphProjector):
    pass

def owner():
    RuntimeProfileBinder()
    deferred = lambda: RuntimeProfileBinder()
"""
    )
    visitor = _ScopedCallVisitor()
    visitor.visit(tree)

    assert Counter(visitor.sites["RuntimeProfileBinder"]) == Counter(
        {"owner": 1, "owner.<lambda>": 1}
    )
    assert _guarded_alias_violations(path, tree) == {
        (path, "renamed_import", "RuntimeProfileBinder as Binder"),
        (path, "constructor_alias", "Alias"),
        (path, "guarded_subclass", "Peer"),
    }


def test_current_entrypoint_construction_counts_are_frozen() -> None:
    composition = _function_node(
        Path("src/loushang/harness/capabilities/composition_runtime.py"),
        "stage_resource_composition_candidate",
    )
    composition_calls = [
        _call_name(node.func)
        for node in ast.walk(composition)
        if isinstance(node, ast.Call)
    ]
    assert composition_calls.count("RuntimeProfileBinder") == 1
    assert composition_calls.count("StagedResourceCompositionCandidate") == 1

    managed = _method_node(
        Path("src/loushang/harness/session/bootstrap_construction.py"),
        "AgentProductConstructionBinding",
        "construct",
    )
    managed_calls = [
        _call_name(node.func)
        for node in ast.walk(managed)
        if isinstance(node, ast.Call)
    ]
    assert managed_calls.count("bind_capabilities") == 1
    assert managed_calls.count("_root_owned_resource_handles") == 1
    assert managed_calls.count("bind_session_capabilities") == 0
    assert managed_calls.count("resolve_session_capability_profile") == 1
    assert managed_calls.count("bind_session_side_question") == 1

    direct = _method_node(
        Path("src/loushang/coding/session/agent_session.py"),
        "AgentSession",
        "__init__",
    )
    direct_calls = [
        _call_name(node.func) for node in ast.walk(direct) if isinstance(node, ast.Call)
    ]
    initializer = next(
        node for node in ast.walk(direct)
        if isinstance(node, ast.Call) and _call_name(node.func) == "initialize_prepared_agent_session"
    )
    assert {
        keyword.arg: _call_name(keyword.value)
        for keyword in initializer.keywords
        if keyword.arg in {"resolve_extensions", "prepare_extensions"}
    } == {
        "resolve_extensions": "resolve_coding_capability_profile",
        "prepare_extensions": "CodingExtensionDeclarationPreflight",
    }

    direct_initializer = _function_node(
        Path("src/loushang/harness/session/bootstrap_construction.py"),
        "initialize_prepared_agent_session",
    )
    initializer_calls = [
        _call_name(node.func)
        for node in ast.walk(direct_initializer)
        if isinstance(node, ast.Call)
    ]
    assert initializer_calls.count("resolve_extensions") == 1
    assert initializer_calls.count("prepare_extensions") == 1
    assert (
        direct_calls.count("initialize_prepared_agent_session"),
        initializer_calls.count("hold_session_construction_resources"),
    ) == (1, 1)

    direct_construction = _function_node(
        Path("src/loushang/harness/session/bootstrap_construction.py"),
        "hold_session_construction_resources",
    )
    direct_construction_calls = [
        _call_name(node.func)
        for node in ast.walk(direct_construction)
        if isinstance(node, ast.Call)
    ]
    assert direct_construction_calls.count("prepare_session_resource_candidate") == 1

    model_call = _method_node(
        Path("src/loushang/harness/session/agent_product.py"),
        "AgentProductSession",
        "__init__",
    )
    model_calls = [
        _call_name(node.func)
        for node in ast.walk(model_call)
        if isinstance(node, ast.Call)
    ]
    assert model_calls.count("RuntimeCapabilityGraphRuntime") == 1
    assert model_calls.count("RuntimeCapabilityGraphBinder") == 1
    assert model_calls.count("RuntimeCapabilityGraphProjector") == 1

    extension_candidate = _method_node(
        Path("src/loushang/harness/extensions/runner.py"),
        "ExtensionRunner",
        "prepare_generation",
    )
    candidate_calls = [
        _call_name(node.func)
        for node in ast.walk(extension_candidate)
        if isinstance(node, ast.Call)
    ]
    assert candidate_calls.count("ExtensionRunner") == 1


def test_extension_generation_has_one_private_publication_entrypoint() -> None:
    assert _construction_sites("_publish_generation") == Counter(
        {
            (
                Path("src/loushang/harness/extensions/runner.py"),
                "PreparedExtensionGeneration.publish",
            )
        }
    )
    publish = _method_node(
        Path("src/loushang/harness/extensions/runner.py"),
        "ExtensionRunner",
        "_publish_generation",
    )
    assert (
        sum(
            1
            for node in ast.walk(publish)
            if isinstance(node, ast.Call) and _call_name(node.func) == "commit_resource"
        )
        == 1
    )


def test_cla6_extension_declaration_preflight_is_value_only_and_precedes_effects() -> (
    None
):
    declaration_tree = _source_tree(EXTENSION_DECLARATION_PATH)
    dto_names = {
        "ExtensionRuntimeCapabilityDeclaration",
        "ExtensionCapabilityDeclarationSnapshot",
    }
    dto_nodes = {
        node.name: node
        for node in declaration_tree.body
        if isinstance(node, ast.ClassDef) and node.name in dto_names
    }
    assert set(dto_nodes) == dto_names
    forbidden_annotation_parts = ("Any", "Callable", "Mapping", "object")
    for dto in dto_nodes.values():
        annotations = (
            ast.unparse(node.annotation)
            for node in dto.body
            if isinstance(node, ast.AnnAssign)
        )
        assert all(
            part not in annotation
            for annotation in annotations
            for part in forbidden_annotation_parts
        )

    for path in EXTENSION_PREFLIGHT_PATHS:
        tree = _source_tree(path)
        imported_modules = {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module is not None
        } | {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        assert not any(
            module.startswith("loushang.harness.capabilities")
            for module in imported_modules
        )
        calls = {
            _call_name(node.func)
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
        }
        assert (
            not {
                "RuntimeCapabilityGraphRuntime",
                "RuntimeCapabilityGraphBinder",
                "RuntimeCapabilityGraphProjector",
            }
            & calls
        )

    reload_generation = _method_node(
        Path("src/loushang/harness/session/resource_refresh.py"),
        "SessionResourceRefreshRuntime",
        "reload_extension_generation",
    )
    call_lines: dict[str, list[int]] = {}
    for node in ast.walk(reload_generation):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node.func)
        if name is not None:
            call_lines.setdefault(name, []).append(node.lineno)
    preflight_line = min(call_lines["declaration_preflight"])
    assert preflight_line < min(call_lines["discover_resources_async"])
    assert preflight_line < min(call_lines["activate"])
    assert preflight_line < min(call_lines["publish"])


def test_graph_binder_reuse_and_validation_precede_provider_construction() -> None:
    bind = _method_node(
        Path("src/loushang/harness/capabilities/graph_binding.py"),
        "RuntimeCapabilityGraphBinder",
        "bind",
    )
    call_lines: dict[str, list[int]] = {}
    for node in ast.walk(bind):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node.func)
        if name is not None:
            call_lines.setdefault(name, []).append(node.lineno)

    construct_line = min(call_lines["construct"])
    assert max(call_lines["_index_bindings"]) < construct_line
    assert max(call_lines["_binding_signatures"]) < construct_line
    assert max(call_lines["_assembly_fingerprint"]) < construct_line

    reuse_checks = [
        node
        for node in ast.walk(bind)
        if isinstance(node, ast.Compare)
        and (
            "assembly_fingerprint == assembly_fingerprint" in ast.unparse(node)
            or "previous.binding_signature == signature" in ast.unparse(node)
        )
    ]
    assert len(reuse_checks) == 2
    assert all(node.lineno < construct_line for node in reuse_checks)


def test_generated_catalog_distinguishes_source_complete_from_mounted() -> None:
    result = subprocess.run(
        [sys.executable, str(CATALOG_GENERATOR_PATH), "--check"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    catalog = CATALOG_PATH.read_text(encoding="utf-8")
    statuses = {
        (capability_id, int(contract_version)): status
        for capability_id, status, contract_version in re.findall(
            r"^\| `([\w.]+)` \| `([\w-]+)`(?:<br>[^|]+)? \| v(\d+) /",
            catalog,
            re.MULTILINE,
        )
    }
    assert statuses == {
        ("coding.arch", 1): "production-mounted",
        ("coding.lsp", 1): "production-mounted",
        ("coding.worker.query", 1): "production-mounted",
        ("coding.workflow", 1): "production-mounted",
        ("harness.model_input", 1): "production-mounted",
        ("harness.resources", 1): "production-mounted",
        ("harness.resources", 2): "source-complete",
        ("harness.resources", 3): "source-complete",
        ("harness.resources", 4): "source-complete",
        ("harness.resources", 5): "production-mounted",
        ("harness.session", 4): "production-mounted",
        ("harness.workspace", 1): "production-mounted",
    }
    coding_lsp_row = next(
        line for line in catalog.splitlines() if line.startswith("| `coding.lsp` |")
    )
    assert "AgentSession" in coding_lsp_row


def test_cla4_resources_provider_has_one_production_mount_owner() -> None:
    assert _construction_sites("resources_capability_provider_binding") == Counter(
        {
            (
                Path("src/loushang/harness/session/session_graph_lifecycle.py"),
                "SessionGraphLifecycle.build_resource_capability_provider_binding",
            ): 1
        }
    )
    for consumer in (
        "ResourceActivationCapabilityConsumer",
        "ResourceCommandPackCapabilityConsumer",
        "ResourcePromptCapabilityConsumer",
        "ResourceToolPackCapabilityConsumer",
    ):
        assert _construction_sites(consumer) == Counter()


def test_cla5_workspace_has_one_product_binding_and_no_direct_session_consumer() -> (
    None
):
    assert _construction_sites("workspace_capability_provider_binding") == Counter(
        {
            (
                Path("src/loushang/harness/session/bootstrap_construction.py"),
                "bind_workspace_execution",
            ): 1
        }
    )
    assert _construction_sites("WorkspaceToolCapabilityConsumer") == Counter()
    assert _construction_sites("WorkspaceProcessCapabilityConsumer") == Counter()


def test_cla7_session_has_one_combined_provider_and_typed_consumer_owner() -> None:
    assert _construction_sites("session_capability_provider_binding") == Counter(
        {
            (
                Path("src/loushang/harness/session/agent_product.py"),
                "AgentProductSession.__init__",
            ): 1
        }
    )
    assert _construction_sites("_ResourceCompositionFacet") == Counter(
        {
            (
                Path("src/loushang/harness/session/session_capability_provider.py"),
                "session_capability_provider_binding.create",
            ): 1
        }
    )
    expected_private_facet_owner = Counter(
        {
            (
                Path("src/loushang/harness/session/session_capability_provider.py"),
                "session_capability_provider_binding.create",
            ): 1
        }
    )
    assert _construction_sites("_WorkspaceToolFacet") == expected_private_facet_owner
    assert _construction_sites("_WorkspaceProcessFacet") == expected_private_facet_owner
    assert _construction_sites("SessionSideQuestionCapabilityConsumer") == Counter(
        {
            (
                Path("src/loushang/harness/session/session_graph_lifecycle.py"),
                "SessionGraphLifecycle.prepare_candidate_session_graph",
            ): 1
        }
    )
    assert _construction_sites("SessionTranscriptCapabilityConsumer") == Counter(
        {
            (
                Path("src/loushang/harness/session/session_graph_lifecycle.py"),
                "SessionGraphLifecycle.prepare_candidate_session_graph",
            ): 1
        }
    )
    assert _construction_sites(
        "SessionResourceCompositionCapabilityConsumer"
    ) == Counter(
        {
            (
                Path("src/loushang/harness/session/session_graph_lifecycle.py"),
                "SessionGraphLifecycle.prepare_candidate_session_graph",
            ): 1
        }
    )
    expected_session_consumer_owner = Counter(
        {
            (
                Path("src/loushang/harness/session/session_graph_lifecycle.py"),
                "SessionGraphLifecycle.prepare_candidate_session_graph",
            ): 1
        }
    )
    assert (
        _construction_sites("SessionWorkspaceToolCapabilityConsumer")
        == expected_session_consumer_owner
    )
    assert (
        _construction_sites("SessionWorkspaceProcessCapabilityConsumer")
        == expected_session_consumer_owner
    )


def test_cla4_session_has_no_peer_resource_profile_owner() -> None:
    for path in (
        Path("src/loushang/harness/session/agent_product.py"),
        Path("src/loushang/harness/session/agent_adapter.py"),
        Path("src/loushang/harness/session/composition.py"),
        Path("src/loushang/harness/session/operations_runtime.py"),
    ):
        assert "_capability_runtime" not in path.read_text(encoding="utf-8")

    coding_tree = _source_tree(Path('src/loushang/coding/composition/bootstrap.py'))
    construction = next(
        node.value
        for node in coding_tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == "_CODING_AGENT_PRODUCT_CONSTRUCTION"
            for target in node.targets
        )
    )
    assert isinstance(construction, ast.Call)
    keywords = {keyword.arg for keyword in construction.keywords}
    assert "resolve_session_capability_profile" in keywords
    assert "bind_session_capabilities" not in keywords


def test_cla7d_continuity_has_one_process_authority_and_typed_reference() -> None:
    assert _construction_sites("ContinuityHub") == Counter(
        {
            (
                Path("src/loushang/harness/continuity/hub.py"),
                "build_continuity_hub",
            ): 1
        }
    )
    assert _construction_sites("StableContinuityReference") == Counter(
        {
            (
                Path("src/loushang/harness/continuity/hub.py"),
                "ContinuityHub.reference",
            ): 1
        }
    )
    for root in (
        Path("src/loushang/harness/session"),
        Path("src/loushang/harnesstui"),
        Path("src/loushang/coding/cli"),
        Path("src/loushang/coding/ui"),
    ):
        for path in root.rglob("*.py"):
            assert "ContinuityHub" not in path.read_text(encoding="utf-8"), path
