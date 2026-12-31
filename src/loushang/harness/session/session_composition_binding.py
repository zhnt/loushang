"""Phase-port assembly for AgentProductSession composition."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from loushang.harness.capabilities.tool_intent import DefaultToolProfileSnapshot
from loushang.harness.capabilities.tools import ToolSelection
from loushang.harness.session.command_controller import StandardSessionCommandController
from loushang.harness.session.commands.execution import StandardSessionCommandPorts
from loushang.harness.session.composition import (
    SessionCompositionPorts,
    SessionFoundationInputs,
    SessionMaintenanceInputs,
    SessionProductInputs,
    SessionResourceCompositionPorts,
    SessionWorkspaceCompositionPorts,
)
from loushang.harness.session.diagnostics import SessionDiagnosticsRuntime

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import AgentProductSession


class SessionCompositionBinding:
    """Bind an AgentProductSession's collaborators into three-phase composition ports."""

    def __init__(self, session: AgentProductSession) -> None:
        self._session = session

    def composition_ports(
        self,
        *,
        allowed_tool_names: list[str] | ToolSelection | None,
        active_tool_names: list[str] | None,
        default_tool_profile: DefaultToolProfileSnapshot,
        show_empty_tool_prompt: bool,
    ) -> SessionCompositionPorts:
        session = self._session

        def build_command_controller(
            diagnostics_runtime: SessionDiagnosticsRuntime,
        ) -> StandardSessionCommandController:
            return StandardSessionCommandController(
                session_manager=session.session_manager,
                get_extension_runner=lambda: session._extension_runner,
                get_resource_bundle=lambda: session.resource_bundle,
                get_effective_skills=session._effective_skill_summaries,
                get_skill_body_loader=session._skill_body_loader,
                skill_body_authority=(
                    "catalog_required"
                    if session._initial_resource_catalog_bootstrap is not None
                    else "legacy_explicit"
                ),
                get_diagnostics_service=lambda: session.diagnostics_service,
                diagnostics_runtime=diagnostics_runtime,
                standard_ports=StandardSessionCommandPorts(
                    get_session_info=session._get_builtin_session_info,
                    set_session_name=session.set_session_name,
                    export_html=session.export_to_html,
                    export_jsonl=session.export_to_jsonl,
                    export_bundle=session.export_to_bundle,
                    compact=session.compact,
                    reload=session.reload_extension_runtime,
                    get_recent_assistant_texts=session.get_recent_assistant_texts,
                    get_last_assistant_text=session.get_last_assistant_text,
                    copy_text=session._copy_product_text,
                    get_changelog=lambda args: session._get_product_changelog(
                        session.session_manager.get_cwd(), args
                    ),
                    new_session=session._new_session_from_extension,
                    resume_session=session._switch_session_from_extension,
                    fork_session=session._fork_from_extension,
                    clone_session=session._extension_replacement_controller.clone_session,
                    navigate_tree=session._navigate_tree_from_extension,
                    import_session=session._extension_replacement_controller.import_session,
                    get_active_tool_names=session.get_active_tool_names,
                    get_all_tools=session._get_command_tool_infos,
                    is_tool_allowed=lambda name: (
                        session._composition.tool_controller.is_tool_allowed(name)
                    ),
                    set_active_tools=session.set_active_tools,
                    get_default_active_tool_names=session._default_active_tool_names,
                    get_extensions=session.list_extensions,
                ),
                command_generations=session._command_generation_registry,
                registered_tools=lambda: (
                    session._composition.tool_controller.get_available_tool_infos()
                ),
                pack_composer=cast(
                    Any,
                    session._resource_capability_ports.commands,
                ),
            )

        return SessionCompositionPorts(
            agent=session.agent,
            session_manager=session.session_manager,
            settings=session._settings_controller,
            product_id=session.capability_profile.product_id,
            resources=SessionResourceCompositionPorts(
                activation=session._resource_capability_ports.activation,
                skill_activation=session._resource_capability_ports.skills,
                prompt_sections=session._resource_capability_ports.prompt,
                tool_packs=session._resource_capability_ports.tools,
                command_packs=session._resource_capability_ports.commands,
            ),
            workspace=SessionWorkspaceCompositionPorts(
                operation_bindings=(
                    session._workspace_capability_ports.operation_bindings
                    if session._workspace_capability_binding is not None
                    else {}
                ),
            ),
            foundation=SessionFoundationInputs(
                resource_loader=session._resource_loader,
                get_resource_bundle=lambda: session.resource_bundle,
                get_effective_skills=session._effective_skill_summaries,
                tool_registry=session._tool_registry,
                allowed_tool_names=allowed_tool_names,
                active_tool_names=active_tool_names,
                default_tool_profile=default_tool_profile,
                show_empty_tool_prompt=show_empty_tool_prompt,
                base_prompt=session._base_prompt,
                diagnostics_service=session.diagnostics_service,
                tool_exec_service=session._tool_exec_service,
                approval_resolver=session._approval_runtime.resolver,
                tool_policy_evaluator=session._tool_policy_evaluator,
                apply_context=session._apply_agent_transcript_context,
                refresh_agent_messages=session._refresh_agent_messages,
                dispatch_event=session._dispatch_event,
                record_runtime_exception=session._record_runtime_exception,
                before_bash=session._before_bash,
                get_bash_definition=session._get_bash_definition,
                create_bash_call_id=session._create_bash_call_id,
                get_resource_watch_paths=session._resource_watch_paths,
                prepare_resource_refresh=session._prepare_resource_refresh,
                rebuild_prompt_and_tools_view=session._rebuild_prompt_and_tools_view,
                set_resource_bundle=session._set_resource_bundle,
                record_extension_runtime_diagnostic=(
                    session._record_extension_runtime_diagnostic
                ),
                extension_declaration_preflight=(
                    session._extension_declaration_preflight
                ),
                request_evidence=session._request_evidence_runtime,
                refresh_catalog=(
                    session._refresh_resource_catalog
                    if session._resource_catalog_refresh_bootstrap_factory is not None
                    else None
                ),
                resource_catalog_refresh_lock=session._resource_catalog_refresh_lock,
            ),
            maintenance=SessionMaintenanceInputs(
                execute_compaction=session._execute_product_compaction,
                before_compaction=session._before_product_compaction,
                after_compaction=session._after_product_compaction,
                sleep_for_retry=session._retry_sleep,
                get_compaction_capability=(
                    session._transcript_capability_ports.compaction_capability
                ),
                single_call_capacity_probe=session._single_call_capacity_probe,
            ),
            product=SessionProductInputs(
                model_registry=session.model_registry,
                api_registry=session.api_registry,
                extension_runner=session._extension_runner,
                session_start_event=session._session_start_event,
                footer_data_provider=session.footer_data_provider,
                command_controller=build_command_controller,
                extension_provider_controller=session._extension_provider_controller,
                extension_replacement_controller=(
                    session._extension_replacement_controller
                ),
                extension_runtime_binding_factory=(
                    session._extension_runtime_binding_factory
                ),
                extension_bridge=session._extension_bridge,
                get_context_usage=lambda: session.get_context_usage(),
                package_controller=session._package_controller,
                execute_branch_summary=lambda entries, signal: (
                    session._branch_summary_runner(
                        custom_instructions=None,
                        replace_instructions=False,
                    )(entries, signal)
                ),
                before_agent_start_system_prompt_options=(
                    session._before_agent_start_system_prompt_options
                ),
                turn_performance=session._turn_start_performance,
                install_selected_model=session._install_selected_model,
                prepare_turn_model=session._prepare_recovered_model,
                require_turn_model=session._require_resumed_model,
            ),
        )
