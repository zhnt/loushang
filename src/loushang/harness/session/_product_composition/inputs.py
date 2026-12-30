"""Session construction options and the manager view used during admission."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, TypedDict

if TYPE_CHECKING:
    from loushang.ai.api_registry import APIRegistry
    from loushang.ai.model import Model
    from loushang.harness.approval import InteractiveApprovalResolver
    from loushang.harness.capabilities import StagedResourceCompositionCandidate
    from loushang.harness.capabilities.provider_binding import (
        CapabilityBundleProviderBinding,
    )
    from loushang.harness.capabilities.tools import ToolSelection
    from loushang.harness.config.agent import SettingsManager
    from loushang.harness.conversation import ConversationHeader
    from loushang.harness.diagnostics.service import DiagnosticsService
    from loushang.harness.extensions.agent import ExtensionRunner
    from loushang.harness.extensions.context import SessionStartEvent
    from loushang.harness.model_catalog import ModelCatalog
    from loushang.harness.policy import PolicyEvaluator
    from loushang.harness.resource_catalog.session_bootstrap import (
        InitialSessionResourceCatalogBootstrap,
    )
    from loushang.harness.resources.loader import ResourceLoader
    from loushang.harness.resources.packages.materializer import PackageMaterializer
    from loushang.harness.resources.packages.product_contract import (
        PackageProductLifecycleInventoryPort,
        PackageProductLifecycleMode,
        PackageProductLifecycleOperationPort,
    )
    from loushang.harness.resources.types import ResourceBundle
    from loushang.harness.sandbox.runtime import SandboxExecutionRuntime
    from loushang.harness.session.agent_product import (
        FooterDataPort,
        ResourceCatalogRefreshBootstrapFactory,
    )
    from loushang.harness.session.legacy_side_question import LegacySideQuestionBinding
    from loushang.harness.session.resource_refresh_gate import (
        ResourceCatalogRefreshGatePort,
    )
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
    from loushang.harness.workspace.exec import ExecCaptureFactory, ExecService


class _PreparedSessionManager(Protocol):
    def get_cwd(self) -> str: ...

    def get_header(self) -> ConversationHeader: ...


class PreparedAgentSessionOptions(TypedDict, total=False):
    """Optional shared inputs for a Session prepared under startup custody."""

    initial_model_override: Model | None
    use_default_model: bool
    settings_manager: SettingsManager | None
    model_registry: ModelCatalog | None
    resource_loader: ResourceLoader | None
    resource_bundle: ResourceBundle | None
    extension_runner: ExtensionRunner | None
    tool_registry: WorkspaceToolRegistry | None
    allowed_tool_names: list[str] | ToolSelection | None
    active_tool_names: list[str] | None
    default_activate_new_tools: bool | None
    show_empty_tool_prompt: bool
    base_prompt: str | None
    diagnostics_service: DiagnosticsService | None
    package_materializer: PackageMaterializer | None
    package_product_lifecycle: PackageProductLifecycleOperationPort | None
    package_product_inventory: PackageProductLifecycleInventoryPort | None
    package_product_lifecycle_mode: PackageProductLifecycleMode
    session_start_event: SessionStartEvent | None
    api_registry: APIRegistry | None
    footer_data_provider: FooterDataPort | None
    exec_service: ExecService | None
    output_capture_factory: ExecCaptureFactory | None
    approval_resolver: InteractiveApprovalResolver | None
    tool_policy_evaluator: PolicyEvaluator | None
    capability_runtime: StagedResourceCompositionCandidate | None
    side_question_binding: LegacySideQuestionBinding | None
    sandbox_runtime: SandboxExecutionRuntime | None
    workspace_capability_binding: CapabilityBundleProviderBinding | None
    initial_resource_catalog_bootstrap: InitialSessionResourceCatalogBootstrap | None
    resource_catalog_refresh_bootstrap_factory: (
        ResourceCatalogRefreshBootstrapFactory | None
    )
    resource_catalog_refresh_lock: ResourceCatalogRefreshGatePort | None
