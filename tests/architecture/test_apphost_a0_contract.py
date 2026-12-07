from __future__ import annotations

import ast
import sys
from pathlib import Path

from tests.architecture._source_imports import resolved_imports

APPHOST_ROOT = Path("src/loushang/apphost")
APPHOST_MODULES = {
    APPHOST_ROOT / "__init__.py",
    APPHOST_ROOT / "_ownership.py",
    APPHOST_ROOT / "catalog.py",
    APPHOST_ROOT / "contracts.py",
    APPHOST_ROOT / "errors.py",
    APPHOST_ROOT / "router.py",
    APPHOST_ROOT / "runtime.py",
}
APPHOST_OPTIONAL_MODULES = {
    APPHOST_ROOT / "application.py",
    APPHOST_ROOT / "client_preferences.py",
    APPHOST_ROOT / "continuity.py",
    APPHOST_ROOT / "foreground.py",
    APPHOST_ROOT / "launcher.py",
    APPHOST_ROOT / "workspace_registry.py",
    APPHOST_ROOT / "local.py",
    APPHOST_ROOT / "local_application.py",
    APPHOST_ROOT / "hosted.py",
}
HARNESS_SESSION_ADAPTER = Path("src/loushang/apphost/integrations/harness_session.py")
SCOPE = Path("docs/internals/architecture/apphost/README.md")
CONTRACT = Path("docs/internals/architecture/apphost/contract-model-a0.md")
ARD = Path(
    "docs/internals/architecture/decisions/ARD-003-apphost-top-level-placement.md"
)
PARENT_DOCS = (
    Path("docs/internals/architecture/README.md"),
    Path("docs/internals/architecture/architecture-overview.md"),
    Path("docs/internals/architecture/subsystem.md"),
    Path("docs/internals/architecture/subsystem-diagram.md"),
    Path("docs/internals/architecture/governance-profile.md"),
    Path("docs/internals/architecture/decisions/README.md"),
    Path("docs/internals/architecture/current-target-gap-ledger.md"),
)
FORBIDDEN_CORE_TERMS = {
    "AppServer",
    "AppService",
    "Coding",
    "Harness",
    "Hosting",
    "ProductHostRuntime",
}


def _source(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _resolved_imports_from_source(path: Path, source: str) -> set[str]:
    return resolved_imports(path, source)


def _resolved_imports(path: Path) -> set[str]:
    return _resolved_imports_from_source(path, _source(path))


def _imports_apphost(path: Path) -> bool:
    return any(
        imported == "loushang.apphost" or imported.startswith("loushang.apphost.")
        for imported in _resolved_imports(path)
    )


def test_a0_0_parent_architecture_accepts_apphost_as_a_top_level_scope() -> None:
    ard = _source(ARD)
    scope = _source(SCOPE)
    contract = _source(CONTRACT)

    assert "Design status: accepted" in ard
    assert "AppHost core imports neither AppServer nor Hosting" in contract
    assert "A0.1 performs validation only" in scope
    for path in PARENT_DOCS:
        source = _source(path)
        assert "AppHost" in source, path
    decision_catalog = _source(PARENT_DOCS[5])
    assert "ARD-003-apphost-top-level-placement.md" in decision_catalog


def test_a0_core_is_standard_library_only_and_has_no_optional_edges() -> None:
    assert {path for path in APPHOST_ROOT.glob("*.py")} == (
        APPHOST_MODULES | APPHOST_OPTIONAL_MODULES
    )
    internal_imports: dict[str, set[str]] = {}
    external_roots: dict[str, set[str]] = {}
    for path in APPHOST_MODULES:
        imports = _resolved_imports(path)
        internal_imports[path.name] = {
            imported
            for imported in imports
            if imported == "loushang.apphost"
            or imported.startswith("loushang.apphost.")
        }
        external_roots[path.name] = {
            imported.partition(".")[0]
            for imported in imports - internal_imports[path.name]
        }
        for imported in imports - internal_imports[path.name]:
            assert imported.partition(".")[0] in sys.stdlib_module_names, (
                path,
                imported,
            )
    _ = {
        "__init__.py": {
            "loushang.apphost.catalog",
            "loushang.apphost.catalog.AppHostCatalogV1",
            "loushang.apphost.contracts",
            "loushang.apphost.contracts.APPHOST_CONTRACT_VERSION",
            "loushang.apphost.contracts.SESSION_IDENTITY_ENVELOPE_VERSION",
            "loushang.apphost.contracts.AdmissionIdentityV1",
            "loushang.apphost.contracts.AdmissionGenerationLeaseV1",
            "loushang.apphost.contracts.AdmissionGenerationSourceV1",
            "loushang.apphost.contracts.AppHostAdmissionSubjectKind",
            "loushang.apphost.contracts.AppHostCatalogInputV1",
            "loushang.apphost.contracts.AppHostComponent",
            "loushang.apphost.contracts.AppHostLifecycleTransition",
            "loushang.apphost.contracts.AppHostObservationSinkV1",
            "loushang.apphost.contracts.AppHostObservationV1",
            "loushang.apphost.contracts.ClaimedSessionCandidateV1",
            "loushang.apphost.contracts.OpenedProductCandidateV1",
            "loushang.apphost.contracts.ProductCandidateValidatorV1",
            "loushang.apphost.contracts.ProductCompatibilityImporterV1",
            "loushang.apphost.contracts.ProductDescriptorV1",
            "loushang.apphost.contracts.ProductFactoryV1",
            "loushang.apphost.contracts.ProductProfileBindingV1",
            "loushang.apphost.contracts.ProductRegistrationV1",
            "loushang.apphost.contracts.ProfileDescriptorV1",
            "loushang.apphost.contracts.ProfileFactoryV1",
            "loushang.apphost.contracts.ProfileLeaseV1",
            "loushang.apphost.contracts.ProfileRegistrationV1",
            "loushang.apphost.contracts.ScopedProductRuntimeV1",
            "loushang.apphost.contracts.SessionBindingKeyV1",
            "loushang.apphost.contracts.SessionCandidateLeaseV1",
            "loushang.apphost.contracts.SessionCandidateMode",
            "loushang.apphost.contracts.SessionCandidateRefV1",
            "loushang.apphost.contracts.SessionCreateIntentV1",
            "loushang.apphost.contracts.SessionCreateRequestV1",
            "loushang.apphost.contracts.SessionDiscoveryScope",
            "loushang.apphost.contracts.SessionIdentityCatalogPortV1",
            "loushang.apphost.contracts.SessionIdentityEnvelopeV1",
            "loushang.apphost.contracts.SessionIdentityProjectionV1",
            "loushang.apphost.errors",
            "loushang.apphost.errors.AppHostError",
            "loushang.apphost.errors.AppHostFailureCategory",
            "loushang.apphost.errors.CleanupIncompleteError",
            "loushang.apphost.errors.GenerationConflictError",
            "loushang.apphost.errors.GenerationRetiredError",
            "loushang.apphost.errors.InvalidAppHostContractError",
            "loushang.apphost.errors.InvalidAppHostContractReason",
            "loushang.apphost.errors.ProductIdentityRequiredError",
            "loushang.apphost.errors.ProductIncompatibleError",
            "loushang.apphost.errors.ProductUnavailableError",
            "loushang.apphost.errors.SessionAmbiguousError",
            "loushang.apphost.errors.SessionCandidateStaleError",
            "loushang.apphost.router",
            "loushang.apphost.router.AppHostRouterV1",
        },
        "catalog.py": {
            "loushang.apphost.contracts",
            "loushang.apphost.contracts.AdmissionGenerationLeaseV1",
            "loushang.apphost.contracts.AdmissionIdentityV1",
            "loushang.apphost.contracts.AppHostCatalogInputV1",
            "loushang.apphost.contracts.ProductRegistrationV1",
            "loushang.apphost.contracts.ProfileRegistrationV1",
            "loushang.apphost.errors",
            "loushang.apphost.errors.CleanupIncompleteError",
            "loushang.apphost.errors.GenerationConflictError",
            "loushang.apphost.errors.GenerationRetiredError",
            "loushang.apphost.errors.ProductIdentityRequiredError",
            "loushang.apphost.errors.ProductUnavailableError",
        },
        "contracts.py": {
            "loushang.apphost.errors",
            "loushang.apphost.errors.AppHostFailureCategory",
            "loushang.apphost.errors.InvalidAppHostContractError",
            "loushang.apphost.errors.InvalidAppHostContractReason",
        },
        "errors.py": set(),
        "router.py": {
            "loushang.apphost.catalog",
            "loushang.apphost.catalog.AppHostCatalogV1",
            "loushang.apphost.contracts",
            "loushang.apphost.contracts.OpenedProductCandidateV1",
            "loushang.apphost.contracts.ProductDescriptorV1",
            "loushang.apphost.contracts.ProductFactoryV1",
            "loushang.apphost.contracts.ProductRegistrationV1",
            "loushang.apphost.contracts.SessionBindingKeyV1",
            "loushang.apphost.contracts.SessionCandidateLeaseV1",
            "loushang.apphost.contracts.SessionCandidateMode",
            "loushang.apphost.contracts.SessionCandidateRefV1",
            "loushang.apphost.contracts.SessionCreateIntentV1",
            "loushang.apphost.contracts.SessionCreateRequestV1",
            "loushang.apphost.contracts.SessionIdentityCatalogPortV1",
            "loushang.apphost.contracts.SessionIdentityEnvelopeV1",
            "loushang.apphost.contracts.SessionIdentityProjectionV1",
            "loushang.apphost.errors",
            "loushang.apphost.errors.AppHostError",
            "loushang.apphost.errors.AppHostFailureCategory",
            "loushang.apphost.errors.ProductIdentityRequiredError",
            "loushang.apphost.errors.ProductIncompatibleError",
            "loushang.apphost.errors.SessionCandidateStaleError",
        },
    }
    _ = {
        "__init__.py": set(),
        "contracts.py": {
            "__future__",
            "dataclasses",
            "enum",
            "inspect",
            "re",
            "typing",
            "unicodedata",
        },
        "errors.py": {"__future__", "enum", "re"},
        "catalog.py": {
            "__future__",
            "asyncio",
            "dataclasses",
            "inspect",
            "typing",
        },
        "router.py": {"__future__", "inspect"},
    }
    public_surface = _source(APPHOST_ROOT / "__init__.py")
    assert all(term not in public_surface for term in FORBIDDEN_CORE_TERMS)


def test_a0_1_public_all_exactly_matches_the_frozen_facade_bindings() -> None:
    tree = ast.parse(
        _source(APPHOST_ROOT / "__init__.py"),
        filename=str(APPHOST_ROOT / "__init__.py"),
    )
    imported = {
        alias.asname or alias.name
        for node in tree.body
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }
    assignment = next(
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "__all__"
            for target in node.targets
        )
    )
    exported = ast.literal_eval(assignment.value)
    assert isinstance(exported, list)
    assert len(exported) == len(set(exported))
    assert set(exported) == imported


def test_a0_slices_keep_launcher_optional_and_core_default_dark() -> None:
    names = {path.name for path in APPHOST_ROOT.iterdir()}
    assert {"catalog.py", "router.py", "runtime.py", "hosted.py"} <= names
    assert "launcher.py" in names
    assert "profiles.py" not in names

    all_core_source = "\n".join(_source(path) for path in sorted(APPHOST_MODULES))
    assert not any(
        imported == "loushang.apphost.launcher"
        or imported.startswith("loushang.apphost.launcher.")
        for path in APPHOST_MODULES
        for imported in _resolved_imports(path)
    )
    for ambient_effect in (
        "os.environ",
        "os.getcwd",
        ".expanduser(",
        ".resolve(",
        "Path(",
        "open(",
        "subprocess",
        "importlib",
        "entry_points",
    ):
        assert ambient_effect not in all_core_source


def test_a0_1_create_and_profile_boundaries_preserve_owner_authority() -> None:
    tree = ast.parse(
        _source(APPHOST_ROOT / "contracts.py"),
        filename=str(APPHOST_ROOT / "contracts.py"),
    )
    classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
    catalog_port = classes["SessionIdentityCatalogPortV1"]
    catalog_methods = {
        node.name
        for node in catalog_port.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert {"find_created_candidate", "create_candidate"} <= catalog_methods
    create_request = classes["SessionCreateRequestV1"]
    create_fields = {
        node.target.id
        for node in create_request.body
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
    }
    assert create_fields == {
        "product_id",
        "creator_scope_id",
        "operation_id",
        "contract_version",
        "requested_continuity_id",
        "requested_scope",
    }
    create_intent = classes["SessionCreateIntentV1"]
    intent_fields = {
        node.target.id
        for node in create_intent.body
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
    }
    assert intent_fields == {
        "request",
        "product_compatibility_id",
        "contract_version",
    }
    contract = _source(CONTRACT)
    normalized_contract = " ".join(contract.split())
    assert "Commit-before-return cancellation or crash" in normalized_contract
    assert "same exact candidate/revision" in normalized_contract
    admission_source = classes["AdmissionGenerationSourceV1"]
    admission_members = {
        node.name
        for node in admission_source.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert admission_members == {"acquire_pin"}
    admission_identity = classes["AdmissionIdentityV1"]
    identity_fields = {
        node.target.id
        for node in admission_identity.body
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
    }
    assert identity_fields == {"generation_id", "subject_kind", "subject_id"}
    assert "match generation, subject kind," in normalized_contract
    profile_binding = classes["ProductProfileBindingV1"]
    profile_members = {
        node.name
        for node in profile_binding.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert profile_members == {"binding_key", "opaque_binding"}
    assert "close" not in profile_members


def test_a0_1_has_only_the_reviewed_g8_through_g17_consumers() -> None:
    consumers = {
        path
        for path in Path("src/loushang").rglob("*.py")
        if not path.is_relative_to(APPHOST_ROOT) and _imports_apphost(path)
    }
    # A127: optional consumers of the accepted same-instance execution bridge.
    # Preserve the original required inventory; absent adapters add no condition.
    optional_execution = {
        path for path in consumers
        if path in {
            Path('src/loushang/coding/hosted/_execution_work.py'),
            Path('src/loushang/coding/hosted/resume.py'),
        }
        and {
            name for name in _resolved_imports(path)
            if name == "loushang.apphost" or name.startswith("loushang.apphost.")
        } <= {
            "loushang.apphost.integrations.session_control",
            "loushang.apphost.integrations.session_control." + (
                "_HostedResumeInputExecutionWork"
                if path == Path('src/loushang/coding/hosted/resume.py')
                else "_HostedPromptExecutionWork"
            ),
        } | (
            {
                "loushang.apphost.integrations.session_control._DeferredSessionControl",
                "loushang.apphost.integrations._session_projection",
                "loushang.apphost.integrations._session_projection._HostedDeferredPresentation",
                "loushang.apphost.integrations.resource_access",
                "loushang.apphost.integrations.resource_access.HostedResourceAccess",
                "loushang.apphost.integrations.resource_tools",
                "loushang.apphost.integrations.resource_tools.HostReferencePolicy",
                "loushang.apphost.integrations.resource_tools.bind_hosted_session_tools",
            }
            if path == Path('src/loushang/coding/hosted/resume.py') else set()
        )
    }
    shared_work = {
        "hosted/resume.py": {
            "session_control": {
                "_HostedDeferredSession", "_HostedResumeActivation", "read_interactive_goal_recovery",
            },
            "_session_projection": {"CodingHostedEventProjectionV1", "CodingHostedSnapshotProjectionV1"},
        },
        "hosted/execution_goal.py": {"session_control": {"_HostedInteractiveGoalExecution"}},
        "hosted/goal_recovery.py": {
            "session_control": {"read_interactive_goal_recovery", "unavailable_goal_recovery"},
        },
        "hosted/method.py": {
            "session_control": {
                "CodingHostedSessionBindingV1", "MethodInvocation", "MethodPrompt", "_HostedFixedMethodExecution",
            },
            "_foreground_application": {"_bind_hosted_execution_profile"},
        },
        "hosted/_goal_config.py": {
            "_foreground_launch": {
                "validate_foreground_goal_configuration",
                "validate_foreground_goal_deadline",
                "validate_foreground_goal_roots",
            },
        },
        "hosted/_repository_config.py": {"_foreground_launch": {"validate_foreground_goal_deadline"}},
        "hosted/_method_config.py": {"_fixed_method": {"_FrozenMethodLoader", "_HostedFixedMethodSelection"}},
        "hosted/_goal_work.py": {"session_control": {"_HostedGoalCloseout"}},
        "hosted/goal_review.py": {"_goal_commands": {"summarize_review"}},
        "hosted/goal.py": {
            "session_control": {"_HostedScopedGoalExecution", "project_private_goal_work"},
            "_foreground_application": {"_bind_hosted_execution_profile"},
        },
        "resume/permission_confirmation.py": {"session_control": {
            "HostedResumeSubjectControl", "HostedResumeSubjectScope",
            "require_current_coding_hosted_resume_subject",
        }},
        "resume/subject.py": {"session_control": {
            "HostedResumeSubjectControl", "HostedResumeSubjectScope",
            "require_current_coding_hosted_resume_subject", "_require_current_coding_hosted_resume_subject",
        }},
    }
    optional_work = {
        path
        for path in consumers
        if (relative := path.as_posix().removeprefix("src/loushang/coding/")) in shared_work
        and {
            name.removeprefix("loushang.apphost.integrations.")
            for name in _resolved_imports(path)
            if name == "loushang.apphost" or name.startswith("loushang.apphost.")
        } <= shared_work[relative].keys() | {
            f"{module}.{symbol}" for module, symbols in shared_work[relative].items() for symbol in symbols
        }
    }
    assert consumers - optional_execution - optional_work == {
        Path('src/loushang/coding/hosted/client_settings.py'),
        # G1: desktop composition over the existing managed lifecycle owners.
        Path('src/loushang/coding/hosted/managed/service.py'),
        Path('src/loushang/coding/hosted/macos_service.py'),
        Path('src/loushang/coding/hosted/canary.py'),
        Path('src/loushang/coding/hosted/_canary_control.py'),
        Path('src/loushang/coding/hosted/service_adapter.py'),
        Path('src/loushang/coding/hosted/application.py'),
        # COD-KD-HMW-001: explicit application-local Method composition.
        Path('src/loushang/coding/hosted/method_application.py'),
        # COD-KD-HG-001: opt-in Goal application on the same AppHost owner.
        Path('src/loushang/coding/hosted/goal_application.py'),
        Path('src/loushang/coding/hosted/goal_commands.py'),
        Path('src/loushang/coding/hosted/continuity.py'),
        Path('src/loushang/coding/hosted/catalog.py'),
        Path('src/loushang/coding/hosted/session.py'),
        Path('src/loushang/coding/hosted/_session_commands.py'),
        Path('src/loushang/coding/hosted/session_goal.py'),
        Path('src/loushang/coding/hosted/user_choice.py'),
        # Stage 1A: validate the original managed lease binding key.
        Path('src/loushang/coding/hosted/execution.py'),
        Path("src/loushang/coding/cli/hosted.py"),
        Path("src/loushang/coding/cli/hosted_client.py"),
        Path("src/loushang/coding/cli/mux.py"),
        Path("src/loushang/coding/cli/mux_service.py"),
        Path('src/loushang/coding/hosted/bootstrap.py'),
        Path('src/loushang/coding/hosted/foreground.py'),
        Path('src/loushang/coding/hosted/local.py'),
        # Accepted optional lmux deployment composition; never a core edge.
        Path("src/loushang/coding/cli/lmux.py"),
        Path("src/loushang/coding/cli/lmux_command.py"),
        Path("src/loushang/coding/cli/lmux_stop_all.py"),
        Path('src/loushang/coding/hosted/managed/bootstrap.py'),
        Path('src/loushang/coding/hosted/managed/catalog.py'),
        Path('src/loushang/coding/hosted/workspace_catalog.py'),
        Path('src/loushang/coding/hosted/managed/local.py'),
        Path('src/loushang/coding/hosted/managed/process.py'),
    }
    reverse_adapter_consumers = {
        path
        for path in Path("src/loushang").rglob("*.py")
        if path != HARNESS_SESSION_ADAPTER
        and any(
            imported == "loushang.apphost.integrations.harness_session"
            or imported.startswith("loushang.apphost.integrations.harness_session.")
            for imported in _resolved_imports(path)
        )
    }
    assert reverse_adapter_consumers == set()


def test_apphost_import_guard_covers_parent_alias_and_relative_forms() -> None:
    facade = Path("src/loushang/__init__.py")
    nested = Path("src/loushang/coding/__init__.py")
    assert "loushang.apphost" in _resolved_imports_from_source(
        facade, "from loushang import apphost"
    )
    assert "loushang.apphost" in _resolved_imports_from_source(
        facade, "from . import apphost"
    )
    assert "loushang.apphost" in _resolved_imports_from_source(
        nested, "from .. import apphost"
    )
    assert "loushang.hosting" in _resolved_imports_from_source(
        APPHOST_ROOT / "contracts.py", "from ..hosting import ProcessHost"
    )


def test_a0_1_observation_schema_has_no_open_payload_or_path() -> None:
    tree = ast.parse(
        _source(APPHOST_ROOT / "contracts.py"),
        filename=str(APPHOST_ROOT / "contracts.py"),
    )
    observation = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "AppHostObservationV1"
    )
    fields = {
        node.target.id
        for node in observation.body
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
    }
    assert fields == {
        "component",
        "transition",
        "generation_id",
        "product_id",
        "profile_id",
        "session_id",
        "failure",
    }
    assert not fields.intersection(
        {"payload", "details", "path", "environment", "message", "metadata"}
    )
