"""Capability graph preparation for AgentProductSession."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import TYPE_CHECKING, cast

from loushang.harness.capabilities import (
    MODEL_INPUT_CAPABILITY_DEFINITION,
    MODEL_INPUT_PREPARATION_REQUIREMENT,
    WORKSPACE_CAPABILITY_DEFINITION,
    CapabilityBundleProviderBinding,
    CapabilityGraphPlanRequest,
    RuntimeCapabilityGraphPlanner,
)
from loushang.harness.capabilities.component_host import (
    CapabilityComponentAdmissionStart,
)
from loushang.harness.capabilities.resources_consumers import (
    ResourceSkillDiscoveryCatalogCapabilityConsumer,
)
from loushang.harness.capabilities.resources_contracts import (
    RESOURCES_CAPABILITY_DEFINITION_V5,
    RESOURCES_SKILL_DISCOVERY_CATALOG_LOAD_REQUIREMENT,
)
from loushang.harness.capabilities.resources_provider import (
    resources_capability_provider_binding,
)
from loushang.harness.capabilities.session_contracts import (
    SESSION_CAPABILITY_DEFINITION,
    SESSION_RESOURCE_COMPOSITION_REQUIREMENT,
    SESSION_SIDE_QUESTION_REQUIREMENT,
    SESSION_TRANSCRIPT_REQUIREMENT,
    SESSION_WORKSPACE_PROCESS_REQUIREMENT,
    SESSION_WORKSPACE_TOOL_REQUIREMENT,
)
from loushang.harness.resource_catalog.session_bootstrap import (
    InitialExtensionGenerationHost,
    InitialSessionResourcePublication,
)
from loushang.harness.resources.types import ResourceBundle
from loushang.harness.runtime._owned_tasks import _await_cancellation_atomic
from loushang.harness.session.capability_composition_inputs import (
    PreparedSessionCapabilityComponent,
    SessionCapabilityConsumerCapture,
    SessionCapabilityOwnerAdmissionStart,
    SessionCapabilityOwnerGenerationStagingError,
    SessionCapabilityWorkerComponentRequest,
    StagedSessionCapabilityOwnerGeneration,
    commit_session_capability_owner_generations,
    dispose_session_capability_owner_generations,
    stage_session_capability_owner_generations,
    validate_session_capability_owner_generation_bindings,
)
from loushang.harness.session.model_call import SessionModelCallCapabilityConsumer
from loushang.harness.session.session_capability_consumer import (
    SessionResourceCompositionCapabilityConsumer,
    SessionSideQuestionCapabilityConsumer,
    SessionTranscriptCapabilityConsumer,
    SessionWorkspaceProcessCapabilityConsumer,
    SessionWorkspaceToolCapabilityConsumer,
)

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import AgentProductSession


class SessionGraphLifecycle:
    """Prepare and publish the pinned Session Capability graph under live admission."""

    def __init__(self, session: AgentProductSession) -> None:
        self._session = session

    def build_resource_capability_provider_binding(
        self,
        *,
        enable_skill_catalog_v5: bool = False,
    ) -> CapabilityBundleProviderBinding:
        """Freeze the current Resource candidate through one mount-owner seam."""
        session = self._session

        candidate = session._require_staged_resource_candidate()
        return resources_capability_provider_binding(
            profile=candidate.profile,
            scope_instance_id=session._capability_graph_runtime.runtime_id,
            staged_candidate=candidate,
            enable_skill_catalog_v5=enable_skill_catalog_v5,
        )

    def replace_initial_resource_catalog_graph_inputs(self) -> None:
        session = self._session
        resource_binding = self.build_resource_capability_provider_binding(
            enable_skill_catalog_v5=True
        )
        if resource_binding.provider.implementation_version != 5:
            raise RuntimeError(
                "initial Resource Catalog did not select the v5 Resources Provider"
            )
        composition_inputs = session._capability_composition_inputs
        external_definitions = (
            tuple(
                item.definition
                for item in composition_inputs.resolved_providers.entries
            )
            if composition_inputs is not None
            else ()
        )
        external_providers = (
            composition_inputs.resolved_providers.providers
            if composition_inputs is not None
            else ()
        )
        workspace_binding = session._workspace_capability_binding
        definitions = (
            MODEL_INPUT_CAPABILITY_DEFINITION,
            RESOURCES_CAPABILITY_DEFINITION_V5,
            SESSION_CAPABILITY_DEFINITION,
            *((WORKSPACE_CAPABILITY_DEFINITION,) if workspace_binding else ()),
            *external_definitions,
        )
        providers = (
            session._model_call_capability_binding.provider_binding.provider,
            resource_binding.provider,
            session._session_capability_binding.provider,
            *((workspace_binding.provider,) if workspace_binding else ()),
            *external_providers,
        )
        if composition_inputs is not None:
            composition_inputs.product_composition.consumer_requirements.validate_provider_metadata(
                providers
            )
        session._resource_capability_binding = resource_binding
        session._session_capability_plan = RuntimeCapabilityGraphPlanner().plan(
            CapabilityGraphPlanRequest(
                product_id=session._capability_graph_runtime.product_id,
                roots=session._session_capability_plan.roots,
                definitions=definitions,
                providers=providers,
            )
        )

    def capture_initial_resource_publication(self) -> object:
        session = self._session
        return (
            session._resource_catalog_snapshot,
            session._resource_catalog_projection,
            session.resource_bundle,
        )

    def restore_initial_resource_publication(self, previous: object) -> None:

        session = self._session
        if not isinstance(previous, tuple) or len(previous) != 3:
            raise TypeError("initial Resource publication snapshot is invalid")
        catalog, projection, bundle = previous
        if bundle is not None and not isinstance(bundle, ResourceBundle):
            raise TypeError("initial Resource publication Bundle is invalid")
        session._resource_catalog_snapshot = catalog
        session._resource_catalog_projection = projection
        session._restore_resource_loader_catalog_projection(projection)
        session._set_resource_bundle(bundle)
        session._rebuild_prompt_and_tools_view()

    async def prepare_candidate_session_graph(
        self,
        *,
        require_current_admission: Callable[[], None],
    ) -> SessionModelCallCapabilityConsumer:
        """Prepare the original graph under a Product's live admission check.

        This internal owner path does not change Product execution readiness.
        The Product must retain its invocation gate until input/effect settlement
        and Runtime publication. Ordinary callers use the execution-ready check.
        """
        session = self._session

        session._require_candidate_preparation_admission(require_current_admission)
        consumer = session._model_call_consumer
        if consumer is not None:
            return consumer
        async with session._model_call_bind_lock:
            session._require_candidate_preparation_admission(require_current_admission)
            consumer = session._model_call_consumer
            if consumer is not None:
                return consumer
            if (
                session._capability_owner_generations
                or session._pending_capability_components
                or session._capability_graph_runtime.has_pending_retirements
            ):
                raise RuntimeError(
                    "Session Capability composition cleanup is pending; "
                    "the Session must retire before another prepare."
                )
            binding = session._model_call_capability_binding
            prepared_components: list[PreparedSessionCapabilityComponent] = []
            owner_generations: tuple[StagedSessionCapabilityOwnerGeneration, ...] = ()
            owner_starts: list[SessionCapabilityOwnerAdmissionStart] = []
            component_starts: dict[int, CapabilityComponentAdmissionStart] = {}
            resource_consumer_installed = False
            skill_catalog_consumer_installed = False
            try:
                composition_inputs = session._capability_composition_inputs
                component_host = session._capability_component_host
                if composition_inputs is not None:
                    admissions, owner_bindings = (
                        validate_session_capability_owner_generation_bindings(
                            admissions=(
                                composition_inputs.product_composition.catalog_admissions
                            ),
                            bindings=session._capability_owner_generation_bindings,
                        )
                    )
                    for admission, owner_binding in zip(
                        admissions, owner_bindings, strict=True
                    ):
                        owner_starts.append(
                            owner_binding.authority_gate.begin(admission)
                        )
                    for request in composition_inputs.component_requests:
                        if isinstance(request, SessionCapabilityWorkerComponentRequest):
                            continue
                        assert component_host is not None
                        component_starts[id(request)] = request.begin_admission(
                            component_host
                        )
                    for request in composition_inputs.component_requests:
                        if isinstance(request, SessionCapabilityWorkerComponentRequest):
                            continue
                        assert component_host is not None
                        prepared_components.append(
                            request.prepare_component(
                                component_host, component_starts[id(request)]
                            )
                        )
                catalog_bootstrap = session._initial_resource_catalog_bootstrap
                if catalog_bootstrap is not None:
                    extension_host = session._extension_runner
                    assert extension_host is not None
                    await catalog_bootstrap.prepare(
                        extension_host=cast(
                            InitialExtensionGenerationHost,
                            extension_host,
                        ),
                        staged_resource_candidate=(
                            session._require_staged_resource_candidate()
                        ),
                        bindings=session._extension_runtime_binding_factory.build(),
                        extension_declaration_preflight=(
                            session._extension_declaration_preflight
                        ),
                    )
                    session._replace_initial_resource_catalog_graph_inputs()
                if composition_inputs is not None:
                    worker_requests = tuple(
                        request
                        for request in composition_inputs.component_requests
                        if isinstance(request, SessionCapabilityWorkerComponentRequest)
                    )
                    if worker_requests:
                        prepared_catalog = (
                            session._require_staged_resource_candidate().prepared_resource_catalog_snapshot
                            if catalog_bootstrap is not None
                            else None
                        )
                        await session._preflight_worker_preparation(prepared_catalog)
                        for request in worker_requests:
                            session._require_candidate_preparation_admission(
                                require_current_admission
                            )
                            prepared_components.append(
                                await request.prepare_component(
                                    session._capability_graph_runtime.generation + 1
                                )
                            )
                session._require_candidate_preparation_admission(
                    require_current_admission
                )
                await session._capability_graph_binder.bind(
                    session._capability_graph_runtime,
                    session._session_capability_plan,
                    tuple(
                        item
                        for item in (
                            binding.provider_binding,
                            session._resource_capability_binding,
                            session._session_capability_binding,
                            session._workspace_capability_binding,
                            *(item.binding for item in prepared_components),
                        )
                        if item is not None
                    ),
                )
                session._require_candidate_preparation_admission(
                    require_current_admission
                )
                for prepared in prepared_components:
                    prepared.commit_after_graph_publication()
                consumer = SessionModelCallCapabilityConsumer(
                    session._capability_graph_runtime.capture(
                        MODEL_INPUT_PREPARATION_REQUIREMENT
                    )
                )
                resource_consumer = SessionResourceCompositionCapabilityConsumer(
                    session._capability_graph_runtime.capture(
                        SESSION_RESOURCE_COMPOSITION_REQUIREMENT
                    )
                )
                if catalog_bootstrap is not None:
                    skill_facets = session._capability_graph_runtime.capture(
                        RESOURCES_SKILL_DISCOVERY_CATALOG_LOAD_REQUIREMENT
                    )
                    skill_catalog = ResourceSkillDiscoveryCatalogCapabilityConsumer(
                        skill_facets
                    )
                    session._resource_skill_catalog_facets = skill_facets
                    session._skill_catalog_consumer = skill_catalog.skill_consumer
                    skill_catalog_consumer_installed = True
                side_question = SessionSideQuestionCapabilityConsumer(
                    session._capability_graph_runtime.capture(
                        SESSION_SIDE_QUESTION_REQUIREMENT
                    )
                )
                transcript_consumer = SessionTranscriptCapabilityConsumer(
                    session._capability_graph_runtime.capture(
                        SESSION_TRANSCRIPT_REQUIREMENT
                    )
                )
                workspace_tools = SessionWorkspaceToolCapabilityConsumer(
                    session._capability_graph_runtime.capture(
                        SESSION_WORKSPACE_TOOL_REQUIREMENT
                    )
                )
                workspace_process = SessionWorkspaceProcessCapabilityConsumer(
                    session._capability_graph_runtime.capture(
                        SESSION_WORKSPACE_PROCESS_REQUIREMENT
                    )
                )
                session._resource_capability_ports.install(
                    consumer=resource_consumer,
                )
                resource_consumer_installed = True
                external_captures: tuple[SessionCapabilityConsumerCapture, ...] = ()
                if composition_inputs is not None:
                    external_captures = tuple(
                        SessionCapabilityConsumerCapture(
                            entry=entry,
                            facets=session._capability_graph_runtime.capture(
                                entry.requirement
                            ),
                        )
                        for entry in composition_inputs.product_composition.consumer_requirements.satisfied_entries
                    )
                    try:
                        owner_generations = await stage_session_capability_owner_generations(
                            admissions=(
                                composition_inputs.product_composition.catalog_admissions
                            ),
                            bindings=session._capability_owner_generation_bindings,
                            captures=external_captures,
                            started_admissions=tuple(owner_starts),
                        )
                    except SessionCapabilityOwnerGenerationStagingError as exc:
                        owner_generations = exc.pending_generations
                        raise
                session._prepare_session_owner_generation_evidence(owner_generations)
                if catalog_bootstrap is not None:
                    retirement = catalog_bootstrap.publish(
                        InitialSessionResourcePublication(
                            capture=session._capture_initial_resource_publication,
                            commit=lambda catalog, projection, bundle: (
                                session._commit_initial_resource_and_owner_publication(
                                    catalog,
                                    projection,
                                    bundle,
                                    owner_generations=owner_generations,
                                )
                            ),
                            restore=session._restore_initial_resource_publication,
                        )
                    )
                    session._pending_resource_catalog_retirements.append(retirement)
                    retirement_reports = await retirement.retire()
                    if any(report.has_failures for report in retirement_reports):
                        from loushang.harness.session.agent_product import (
                            ResourceCatalogRefreshRetirementError,
                        )

                        raise ResourceCatalogRefreshRetirementError(
                            "Initial Extension generation retirement remains pending"
                        )
                    session._pending_resource_catalog_retirements.remove(retirement)
                else:
                    commit_session_capability_owner_generations(owner_generations)
                    session._commit_session_owner_generation_evidence()
                session._require_candidate_preparation_admission(
                    require_current_admission
                )
            except BaseException as error:
                if session._defer_output_capture_rollback():
                    # Keep the original staged owners for disposal outside the
                    # bind lock. The Graph retains its own failed retirement.
                    session._capability_owner_generations = owner_generations
                    session._pending_capability_components = (
                        *session._pending_capability_components,
                        *prepared_components,
                    )
                    error.add_note(
                        "Session rollback retained for output capture cleanup"
                    )
                    raise
                owner_cleanup_failed = False
                if owner_generations:
                    try:
                        await dispose_session_capability_owner_generations(
                            owner_generations
                        )
                    except BaseException as cleanup_error:
                        owner_cleanup_failed = True
                        session._capability_owner_generations = owner_generations
                        error.add_note(
                            "Session owner generation rollback also failed: "
                            f"{cleanup_error!r}"
                        )
                if resource_consumer_installed:
                    session._resource_capability_ports.invalidate()
                if skill_catalog_consumer_installed:
                    session._skill_catalog_consumer = None
                    session._resource_skill_catalog_facets = None
                for prepared in reversed(prepared_components):
                    try:
                        await prepared.abort_uncommitted()
                    except BaseException as cleanup_error:
                        session._pending_capability_components = (
                            prepared,
                            *session._pending_capability_components,
                        )
                        error.add_note(
                            "Prepared component cancellation also failed: "
                            f"{cleanup_error!r}"
                        )
                catalog_rollback_attempted = False
                catalog_bootstrap = session._initial_resource_catalog_bootstrap
                if (
                    catalog_bootstrap is not None
                    and catalog_bootstrap.state != "published"
                ):
                    catalog_rollback_attempted = True
                    rollback_task = asyncio.create_task(
                        catalog_bootstrap.abort(
                            dispose_graph=lambda: (
                                session._capability_graph_binder.dispose(
                                    session._capability_graph_runtime
                                )
                            )
                        )
                    )
                    try:
                        await _await_cancellation_atomic(rollback_task)
                    except BaseException as cleanup_error:
                        error.add_note(
                            "Initial Resource Catalog rollback also failed: "
                            f"{cleanup_error!r}"
                        )
                if (
                    not owner_cleanup_failed
                    and not catalog_rollback_attempted
                    and session._capability_graph_runtime.snapshot is not None
                    and not session._capability_graph_runtime.is_closed
                ):
                    cleanup_task = asyncio.create_task(
                        session._capability_graph_binder.dispose(
                            session._capability_graph_runtime
                        )
                    )
                    try:
                        cleanup_codes = await _await_cancellation_atomic(cleanup_task)
                        if (
                            cleanup_codes
                            and session._capability_graph_runtime.has_pending_retirements
                        ):
                            error.add_note(
                                "Session Capability graph cleanup remains pending: "
                                + ", ".join(cleanup_codes)
                            )
                    except BaseException as cleanup_error:
                        error.add_note(
                            "Session Capability graph cleanup also failed: "
                            f"{cleanup_error!r}"
                        )
                staged_candidate = session._staged_resource_candidate
                if (
                    staged_candidate is not None
                    and staged_candidate.ownership_state == "root_owned"
                ):
                    try:
                        staged_candidate.dispose()
                    except BaseException as cleanup_error:
                        error.add_note(
                            "staged resource candidate cleanup also failed: "
                            f"{cleanup_error!r}"
                        )
                    else:
                        session._staged_resource_candidate = None
                staged_side_question = session._staged_side_question_candidate
                if (
                    staged_side_question is not None
                    and staged_side_question.ownership_state == "root_owned"
                ):
                    try:
                        staged_side_question.dispose()
                    except BaseException as cleanup_error:
                        error.add_note(
                            "staged side-question candidate cleanup also failed: "
                            f"{cleanup_error!r}"
                        )
                    else:
                        session._staged_side_question_candidate = None
                staged_transcript = session._staged_transcript_candidate
                if staged_transcript.ownership_state == "root_owned":
                    try:
                        await staged_transcript.dispose_root_owned()
                    except BaseException as cleanup_error:
                        error.add_note(
                            "staged transcript candidate cleanup also failed: "
                            f"{cleanup_error!r}"
                        )
                raise
            finally:
                for component_start in reversed(tuple(component_starts.values())):
                    component_start.host.abort_admission_start(component_start)
                for start in reversed(owner_starts):
                    start.authority_gate.abort(start)
            # Retain original owners before the remaining candidate cleanup
            # awaits. A failed final admission check must remain disposable.
            session._external_consumer_captures = external_captures
            session._capability_owner_generations = owner_generations
            staged_candidate = session._staged_resource_candidate
            if catalog_bootstrap is not None:
                if (
                    staged_candidate is None
                    or staged_candidate.ownership_state != "graph_owned"
                ):
                    raise RuntimeError(
                        "Resource Catalog graph did not retain its mounted candidate"
                    )
                session._mounted_resource_candidate = staged_candidate
            if (
                staged_candidate is not None
                and staged_candidate.ownership_state == "root_owned"
            ):
                # Graph-wide or node reuse intentionally skipped Provider.create().
                staged_candidate.dispose()
            session._staged_resource_candidate = None
            staged_side_question = session._staged_side_question_candidate
            if (
                staged_side_question is not None
                and staged_side_question.ownership_state == "root_owned"
            ):
                # Graph-wide or node reuse intentionally skipped Provider.create().
                staged_side_question.dispose()
            session._staged_side_question_candidate = None
            if session._staged_transcript_candidate.ownership_state == "root_owned":
                # Graph reuse rejected the freshly supplied transcript candidate.
                await session._staged_transcript_candidate.dispose_root_owned()
            try:
                session._require_candidate_preparation_admission(
                    require_current_admission
                )
            except BaseException:
                session._execution_preparation_failed = True
                raise
            session._workspace_capability_ports.install(
                tools=workspace_tools,
                process=workspace_process,
            )
            session._transcript_capability_ports.install(transcript_consumer)
            session._transcript_consumer = transcript_consumer
            session._side_question_consumer = side_question
            # Retain the original prepared owners used by this exact graph.
            # The graph still owns disposal; these references grant no replay.
            session._published_capability_components = tuple(prepared_components)
            session._published_capability_component_generation = (
                session._capability_graph_runtime.generation
            )
            session._model_call_consumer = consumer
            return consumer
