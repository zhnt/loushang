from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING, Unpack, cast

from loushang.agent import Agent
from loushang.coding.compaction.profiles import _CODING_SUMMARY_RUNTIME
from loushang.coding.composition.base_owners import CodingBaseToolRegistrationSlot
from loushang.coding.composition.base_plugin import (
    _BIND_BASE_REGISTRATIONS,
    CodingBasePluginAssembly,
    CodingBasePluginAssemblyError,
    CodingBasePluginSessionAssembly,
)
from loushang.coding.composition.base_product import (
    CodingBaseProductCompilation,
    CodingBaseProductSessionAssembly,
)
from loushang.coding.composition.capability_metadata import (
    _SESSION_COMMAND_NAME,
    _SESSION_DISABLED_MESSAGE,
    CODING_LSP_EXACT_OWNER_TOOL_NAMES,
    CODING_LSP_SESSION_REQUIREMENT,
)
from loushang.coding.composition.capability_plugins import (
    _CAPABILITY_WORKSPACE,
    CodingCapabilityPluginCompositionAssembly,
    CodingCapabilityPluginCompositionError,
)
from loushang.coding.composition.external_data import (
    CodingExternalDataProductCompilation,
)
from loushang.coding.composition.plan import (
    CODING_CAPABILITY_PROFILE,
    CODING_PRODUCT_ID,
)
from loushang.coding.composition.runtime_admission import (
    CodingExtensionDeclarationPreflight,
    resolve_coding_capability_profile,
)
from loushang.coding.composition.sets import CodingCompositionSetPlan
from loushang.coding.package import load_ordinary_worker_preparation
from loushang.coding.package.product_runtime import CodingProductWorkspaceWitnessV1
from loushang.coding.package.worker_tool_identity import CODING_WORKER_QUERY_TOOL_NAME
from loushang.coding.resources.tool_pack import CODING_SESSION_TOOL_DEFAULTS
from loushang.coding.session.manager import SessionManager
from loushang.harness.multiagent import DelegatedExecutionProfile
from loushang.harness.session.bootstrap_construction import (
    CatalogPreparedSessionPlugins,
    PreparedAgentSessionOptions,
    PreparedSessionPluginTypes,
    initialize_prepared_agent_session,
)
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_STARTUP_EVIDENCE as _COMPOSITION_STARTUP,
)
from loushang.harness.session.plugin_lifecycle.coding import (
    SessionPluginRestartPolicy,
)
from loushang.harness.session.resume import (
    _ResumeContinuationSession,
)
from loushang.harness.session.tool_owner_binding import _SessionLanguageServerAccess
from loushang.harness.transcript.resume_contracts import (
    CodingActivationAttemptV1,
    CodingResumeRecoveryRequired,
)

if TYPE_CHECKING:
    from loushang.coding.package.product_worker_session_composition import (
        CodingProductWorkerOrdinarySessionBinding,
    )
    from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
    from loushang.harness.session.agent_product import (
        WorkerSymbolQueryToolExecution,
    )
    from loushang.harness.workspace.process.lsp_contracts import CodingLspSessionAccess

_PLUGIN_RESTART = SessionPluginRestartPolicy(
    product_label="Coding", code_prefix="coding", base_plugin_id="coding.base",
    deferred_label="LSP", base_error=CodingBasePluginAssemblyError,
    capability_error=CodingCapabilityPluginCompositionError,
)

_PLUGIN_TYPES = PreparedSessionPluginTypes(
    capability=CodingCapabilityPluginCompositionAssembly,
    legacy_base=CodingBasePluginAssembly,
    legacy_session=CodingBasePluginSessionAssembly,
    product_base=CodingBaseProductSessionAssembly,
    workspace_witness=CodingProductWorkspaceWitnessV1,
)


def _copy_to_clipboard(text: str) -> object:
    from loushang.tui.clipboard import copy_to_clipboard

    return copy_to_clipboard(text)


def _read_lsp_access(capture: CapabilityFacetSet) -> CodingLspSessionAccess:
    from loushang.coding.lsp._deferred_generation import CodingDeferredLspGeneration

    return CodingDeferredLspGeneration._access_from(capture)


def _describe_lsp_tools() -> list[dict[str, object]]:
    from loushang.coding.lsp._plugin_tool_owner import CodingLspToolOwner
    from loushang.harness.tools.workspace.language_server import (
        DormantLanguageServerTools,
    )

    return CodingLspToolOwner.describe_dormant_tools(DormantLanguageServerTools())


class AgentSession(
    _SessionLanguageServerAccess, _ResumeContinuationSession[CodingActivationAttemptV1]
):
    """Coding content and policy bound to the shared Agent Product session."""

    _prepared_plugin_types = _PLUGIN_TYPES
    _startup_tool_defaults = CODING_SESSION_TOOL_DEFAULTS
    _capability_tool_packs = _CAPABILITY_WORKSPACE.session_tool_packs
    _worker_query_tool_name = CODING_WORKER_QUERY_TOOL_NAME
    _load_worker_preparation = staticmethod(load_ordinary_worker_preparation)
    _worker_query_peer_denied = "Coding Worker query Tool is reserved for the Product owner"

    _session_plugin_restart = _PLUGIN_RESTART
    _runtime_claim_prefix = "coding-session-runtime:"
    session_manager: SessionManager
    _language_server_plugin_id = "coding.lsp.default"
    _language_server_command_name = _SESSION_COMMAND_NAME
    _language_server_disabled_message = _SESSION_DISABLED_MESSAGE
    _language_server_requirement = CODING_LSP_SESSION_REQUIREMENT
    _read_language_server_access = staticmethod(_read_lsp_access)
    _deferred_tool_names = CODING_LSP_EXACT_OWNER_TOOL_NAMES
    _deferred_tool_denied = "LSP Tool is not allowed in this Session"
    _describe_deferred_tools = staticmethod(_describe_lsp_tools)

    async def get_command_argument_completions(
        self, invocation_name: str, prefix: str,
    ) -> list[object] | None:
        """Offer language server verbs without activating a server or reading a project."""
        if invocation_name == self._language_server_command_name:
            return [
                {"value": verb, "label": verb.strip()}
                for verb in ("status", "stop ") if verb.startswith(prefix)
            ]
        return await super().get_command_argument_completions(invocation_name, prefix)

    def __init__(
        self,
        *,
        agent: Agent,
        session_manager: SessionManager,
        delegated_execution_profile: DelegatedExecutionProfile | None = None,
        coding_composition_plan: CodingCompositionSetPlan | None = None,
        _catalog_plugin_inputs: CatalogPreparedSessionPlugins[
            CodingBasePluginAssembly, CodingCapabilityPluginCompositionAssembly,
            CodingBasePluginSessionAssembly, CodingBaseProductSessionAssembly,
            CodingProductWorkerOrdinarySessionBinding, WorkerSymbolQueryToolExecution,
            CodingExternalDataProductCompilation,
        ] | None = None,
        **construction_options: Unpack[PreparedAgentSessionOptions],
    ) -> None:
        self._plugin_startup_notice = (
            "Chat only. Plugin state needs verification. In this workspace, run "
            'loushang --session-maintenance prepare --workspace . '
            "then reopen this session to use tools."
            if _catalog_plugin_inputs is not None and _catalog_plugin_inputs.admission_pending
            else None
        )
        self._coding_composition_plan = coding_composition_plan
        self.delegated_execution_profile = delegated_execution_profile
        initialize_prepared_agent_session(
            self,
            partial(
                super().__init__,
                copy_to_clipboard=_copy_to_clipboard,
            ),
            agent=agent,
            session_manager=session_manager,
            construction_options=construction_options,
            plugins=_catalog_plugin_inputs,
            bind_owner_publications=partial(
                self._bind_prepared_session_profile,
                base_plugin_id="coding.base",
                product_label="Coding",
                publish_access=self._publish_language_server_access,
            ),
            profile=CODING_CAPABILITY_PROFILE,
            resolve_extensions=resolve_coding_capability_profile,
            summary_runtime=_CODING_SUMMARY_RUNTIME,
            prepare_extensions=CodingExtensionDeclarationPreflight,
            bind_base_packs=_BIND_BASE_REGISTRATIONS,
            base_slot=CodingBaseToolRegistrationSlot,
            capability_packs=self._capability_tool_packs,
            product_id=CODING_PRODUCT_ID, product_label="Coding",
        )

    def session_plugin_states(self) -> dict[str, str]:
        from .plugin_activation import states

        return states(self)

    async def activate_session_plugin(self, key: str, check: Callable[[], None]) -> str:
        from .plugin_activation import activate

        return await activate(self, key, check)

    _resume_label = "Coding Resume"
    _resume_recovery_error = CodingResumeRecoveryRequired
    _resume_candidate_fingerprint_domain = "loushang.coding-resume-candidate/v1"

    @property
    def _resume_transcript(self) -> SessionManager:
        return self.session_manager

    _session_startup_evidence = _COMPOSITION_STARTUP
    _composition_session_info_key = "coding_composition"
    _composition_catalog_schema = "loushang.coding-composition-catalog-selection/v1"
    _missing_composition_receipt_plan = "Coding current composition receipt requires a selected plan"

    def _session_startup_plan(self) -> CodingCompositionSetPlan | None:
        return self._coding_composition_plan

    @property
    def _coding_base_product_compilation(self) -> CodingBaseProductCompilation | None:
        return cast("CodingBaseProductCompilation | None", self._receipt_base)
