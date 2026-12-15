"""Product-neutral workspace tool coordination for composed sessions."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, field
from typing import Any, Protocol

from loushang.ai.types import ToolCall
from loushang.harness.approval import ApprovalResolver
from loushang.harness.capabilities.prompt import PromptSectionComposer
from loushang.harness.capabilities.prompt_assembly import (
    SkillPromptSummary,
    assemble_prompt,
)
from loushang.harness.capabilities.tool_intent import DefaultToolProfileSnapshot
from loushang.harness.capabilities.tools import ToolSelection
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.policy import PolicyEvaluatorChain
from loushang.harness.resources.activation import ResourceActivationRuntime
from loushang.harness.resources.types import ResourceBundle
from loushang.harness.runtime.registration import RegistrationLease, RegistrationOwner
from loushang.harness.session.command_execution import SessionCommands
from loushang.harness.session.execution_configuration import (
    SessionExecutionConfiguration,
)
from loushang.harness.session.tool_runtime import (
    AgentToolPort,
    SessionToolRuntime,
    ToolPromptRebuilder,
)
from loushang.harness.tools.contribution import resolve_tool_contributions
from loushang.harness.tools.core import ToolDefinition, project_tool_definition
from loushang.harness.tools.execution import (
    ToolCallContext,
    ToolExecutionHost,
)
from loushang.harness.tools.workspace.authorization import (
    create_workspace_tool_execution_host,
)
from loushang.harness.tools.workspace.command_updates import CommandUpdates
from loushang.harness.tools.workspace.policy import ToolPolicyEvaluator
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
from loushang.harness.workspace.exec import ExecService

_BUILTIN_TOOL_NAMES: frozenset[str] = frozenset(
    ("bash", "read", "ls", "find", "grep", "write", "edit")
)


class AgentPort(AgentToolPort, Protocol):
    @property
    def system_prompt(self) -> str: ...

    @system_prompt.setter
    def system_prompt(self, value: str) -> None: ...


@dataclass(frozen=True)
class ToolActivationProfile:
    """Deprecated unrevisioned Product profile adapter.

    New composition paths inject :class:`DefaultToolProfileSnapshot`.
    """

    preferred_names: tuple[str, ...] = ()
    builtin_names: frozenset[str] = frozenset()
    activate_new_tools: bool = False

    def default_names(
        self,
        definitions: Iterable[ToolDefinition],
        allowed_names: set[str] | ToolSelection | None = None,
    ) -> list[str]:
        available = [definition.name for definition in definitions]
        if allowed_names is None:
            return []
        if allowed_names is not ToolSelection.ALL:
            return [name for name in available if name in allowed_names]
        available_set = set(available)
        selected = [name for name in self.preferred_names if name in available_set]
        selected.extend(
            name
            for name in available
            if name not in self.builtin_names and name not in selected
        )
        return selected

    def should_activate_new(self, name: str, definition: ToolDefinition) -> bool:
        del definition
        return self.activate_new_tools and name not in self.builtin_names

    def to_snapshot(
        self,
        *,
        profile_id: str = "legacy.harness.tools.default",
    ) -> DefaultToolProfileSnapshot:
        return DefaultToolProfileSnapshot(
            profile_id=profile_id,
            profile_revision=0,
            static_default_names=self.preferred_names,
            automatic_selection_policy_fingerprint="legacy.harness.tools.auto.v1",
            automatic_selection_enabled=self.activate_new_tools,
        )


def create_tool_prompt_rebuilder(
    *,
    agent: AgentPort,
    base_prompt: str,
    get_resource_bundle: Callable[[], ResourceBundle | None],
    get_effective_skills: (
        Callable[[], Sequence[SkillPromptSummary] | None] | None
    ) = None,
    show_empty_tool_prompt: bool = False,
    resource_activation_runtime: ResourceActivationRuntime | None = None,
    prompt_section_composer: PromptSectionComposer | None = None,
) -> ToolPromptRebuilder:
    """Build the prompt callback bound to a Product's Agent and resources."""

    activation = resource_activation_runtime or ResourceActivationRuntime()
    composer = prompt_section_composer or PromptSectionComposer()

    def rebuild(active_definitions: list[ToolDefinition] | None) -> None:
        agent.system_prompt = _render_tool_prompt(
            active_definitions, base_prompt=base_prompt, bundle=get_resource_bundle(),
            show_empty_tool_prompt=show_empty_tool_prompt, activation=activation,
            skills=get_effective_skills() if get_effective_skills is not None else None,
            composer=composer,
        )

    return rebuild


def _render_tool_prompt(
    definitions: list[ToolDefinition] | None, *, base_prompt: str,
    bundle: ResourceBundle | None, show_empty_tool_prompt: bool,
    activation: ResourceActivationRuntime, skills: Sequence[SkillPromptSummary] | None,
    composer: PromptSectionComposer,
) -> str:
    if show_empty_tool_prompt and definitions is None:
        definitions = []
    return assemble_prompt(
        base_prompt=base_prompt, resource_bundle=bundle, tool_definitions=definitions,
        tool_prompt="Available tools:\n(none)" if show_empty_tool_prompt and definitions == [] else None,
        resource_activation=activation.activate(bundle), skill_summaries=skills,
        prompt_section_composer=composer,
    ).system_prompt


@dataclass
class SessionToolController:
    """Coordinate workspace tools using Product-injected policy ports."""

    agent: AgentPort
    get_cwd: Callable[[], str]
    tool_registry: WorkspaceToolRegistry | None
    allowed_tool_names: set[str] | ToolSelection | None
    initial_active_tool_names: list[str]
    base_prompt: str
    get_resource_bundle: Callable[[], ResourceBundle | None]
    get_diagnostics_service: Callable[[], DiagnosticsService | None]
    emit_tool_audit_event: Callable[[dict[str, object]], Awaitable[None]] | None = None
    default_activate_new_tools: bool = False
    default_tool_profile: DefaultToolProfileSnapshot | None = None
    activation_profile: ToolActivationProfile | None = None
    show_empty_tool_prompt: bool = False
    resource_activation_runtime: ResourceActivationRuntime = field(
        default_factory=ResourceActivationRuntime
    )
    prompt_section_composer: PromptSectionComposer = field(
        default_factory=PromptSectionComposer
    )
    get_exec_service: Callable[[], ExecService | None] | None = None
    get_approval_resolver: Callable[[], ApprovalResolver | None] | None = None
    policy_evaluator: ToolPolicyEvaluator | None = None
    operation_bindings: Mapping[str, object] = field(default_factory=dict)
    get_effective_skills: Callable[[], Sequence[SkillPromptSummary] | None] | None = (
        None
    )
    command_scope: SessionCommands = field(default_factory=SessionCommands, init=False, repr=False)
    _runtime: SessionToolRuntime = field(init=False, repr=False)
    _execution_host: ToolExecutionHost = field(init=False, repr=False)
    _execution_configuration: SessionExecutionConfiguration | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.tool_registry is None:
            if self.agent.tools:
                raise TypeError(
                    "Harness sessions require explicitly bound ToolDefinitions; "
                    "raw preinstalled AgentTool values are not admitted"
                )
            self.tool_registry = WorkspaceToolRegistry()
        tool_registry = self.tool_registry
        policy_evaluator = self.policy_evaluator
        if policy_evaluator is None:
            from loushang.harness.policy_engine import PolicyEngine

            policy_evaluator = PolicyEngine()
        approval_resolver = (
            self.get_approval_resolver()
            if self.get_approval_resolver is not None
            else None
        )
        self._execution_host = create_workspace_tool_execution_host(
            commands=self.command_scope,
            policy_evaluator=PolicyEvaluatorChain((policy_evaluator, self)),
            approval_resolver=approval_resolver,
        )
        tool_registry.bind_execution_host(self._execution_host)
        profile = self.default_tool_profile
        legacy_profile: ToolActivationProfile | None = None
        if profile is None:
            if self.activation_profile is None:
                raise TypeError(
                    "SessionToolController requires an injected revisioned "
                    "default Tool profile"
                )
            legacy_profile = self.activation_profile
            profile = self.activation_profile.to_snapshot()

        def legacy_default_names() -> list[str]:
            if legacy_profile is not None:
                return legacy_profile.default_names(
                    tool_registry.list_enabled_definitions(),
                    self.allowed_tool_names,
                )
            names = list(profile.static_default_names)
            if profile.automatic_selection_enabled:
                for definition in tool_registry.list_enabled_definitions():
                    if definition.name not in names:
                        names.append(definition.name)
            if self.allowed_tool_names is None:
                names = []
            elif self.allowed_tool_names is not ToolSelection.ALL:
                names = [name for name in names if name in self.allowed_tool_names]
            return names

        excluded_automatic_names = frozenset(profile.automatic_selection_excluded_names)

        self._runtime = SessionToolRuntime(
            agent=self.agent,
            tool_registry=tool_registry,
            allowed_tool_names=self.allowed_tool_names,
            initial_active_tool_names=self.initial_active_tool_names,
            default_active_tool_names=legacy_default_names,
            should_activate_new_tool=(
                legacy_profile.should_activate_new
                if legacy_profile is not None
                else lambda name, _definition: (
                    profile.automatic_selection_enabled
                    and name not in excluded_automatic_names
                )
            ),
            build_tool_context=self.build_tool_context,
            rebuild_prompt=create_tool_prompt_rebuilder(
                agent=self.agent,
                base_prompt=self.base_prompt,
                get_resource_bundle=self.get_resource_bundle,
                get_effective_skills=self.get_effective_skills,
                show_empty_tool_prompt=self.show_empty_tool_prompt,
                resource_activation_runtime=self.resource_activation_runtime,
                prompt_section_composer=self.prompt_section_composer,
            ),
            resolve_contributions=resolve_tool_contributions,
        )

    def get_active_tool_names(self) -> list[str]:
        return self._runtime.get_active_tool_names()

    def bind_execution_configuration(self, owner: SessionExecutionConfiguration) -> None:
        if self._execution_configuration is not None and self._execution_configuration is not owner:
            raise ValueError("tool controller already has an execution configuration owner")
        self._execution_configuration = owner
        self.command_scope.child_scope = self._command_child_scope

    def _command_child_scope(self) -> AbstractContextManager[None]:
        owner = self._execution_configuration
        if owner is None:
            return nullcontext()
        reservation = owner.admission.require_execution_actor()
        if reservation is None:
            return nullcontext()
        return owner.admission.execution_scope(reservation)()

    async def evaluate(self, subject, /):
        if self._execution_configuration is not None:
            return await self._execution_configuration.evaluate(subject)
        return None

    def render_execution_prompt(self, tool_names: tuple[str, ...]) -> str:
        """Use the original assembler without publishing a new baseline."""
        active = set(self.get_active_tool_names())
        if not set(tool_names) <= active:
            raise ValueError("execution tools must restrict the current selection")
        definitions, names = self._runtime.resolve_active_tool_definitions(tool_names)
        if set(names) != set(tool_names):
            raise ValueError("execution tool selection is no longer available")
        return _render_tool_prompt(
            definitions, base_prompt=self.base_prompt, bundle=self.get_resource_bundle(),
            show_empty_tool_prompt=self.show_empty_tool_prompt,
            activation=self.resource_activation_runtime,
            skills=self.get_effective_skills() if self.get_effective_skills is not None else None,
            composer=self.prompt_section_composer,
        )

    def get_all_tools(self) -> list[ToolDefinition]:
        return self._runtime.get_all_tools()

    def get_all_tool_infos(self) -> list[dict[str, object]]:
        return self._tool_infos(self.get_all_tools())

    def get_available_tool_infos(self) -> list[dict[str, object]]:
        return self._tool_infos(self._runtime.get_available_tools())

    def _tool_infos(self, definitions: list[ToolDefinition]) -> list[dict[str, object]]:
        return [
            project_tool_definition(
                definition,
                self.tool_source_info(definition.name),
                builtin_names=_BUILTIN_TOOL_NAMES,
            )
            for definition in definitions
        ]

    def get_tool_definition(self, name: str) -> ToolDefinition | None:
        return self._runtime.get_tool_definition(name)

    def apply_active_tools(self, tool_names: list[str]) -> None:
        self._runtime.apply_active_tools(tool_names)

    def activate_tool_names(self, tool_names: list[str]) -> None:
        self._runtime.activate_tool_names(tool_names)

    def build_tool_context(self, *, tool_call_id: str) -> ToolCallContext:
        return ToolCallContext(
            tool_call_id=tool_call_id,
            cwd=self.get_cwd(),
            diagnostics=self.get_diagnostics_service(),
            exec_service=(
                self.get_exec_service() if self.get_exec_service is not None else None
            ),
            model=getattr(self.agent, "model", None),
            event_sink=(
                self._emit_tool_audit_event
                if self.emit_tool_audit_event is not None
                else None
            ),
            operation_bindings=self.operation_bindings,
        )

    async def execute_tool_definition(
        self,
        definition: ToolDefinition,
        *,
        tool_call_id: str,
        arguments: dict[str, Any],
        signal: object | None = None,
        on_update: object | None = None,
        operation_bindings: Mapping[str, object] | None = None,
    ) -> object:
        base = self.build_tool_context(tool_call_id=tool_call_id)
        return await self._execution_host.dispatch(
            definition,
            ToolCall(
                type="toolCall",
                id=tool_call_id,
                name=definition.name,
                arguments=dict(arguments),
            ),
            ToolCallContext(
                tool_call_id=tool_call_id,
                cwd=base.cwd,
                diagnostics=base.diagnostics,
                signal=signal,
                model=base.model,
                event_sink=base.event_sink,
                exec_service=base.exec_service,
                on_update=CommandUpdates(on_update if callable(on_update) else None, user=True),
                operation_bindings={
                    **(operation_bindings or {}),
                    **self.operation_bindings,
                },
            ),
        )

    def resolve_active_tool_definitions(
        self, tool_names: list[str]
    ) -> tuple[list[ToolDefinition], list[str]]:
        return self._runtime.resolve_active_tool_definitions(tool_names)

    def is_tool_allowed(self, name: str) -> bool:
        return self._runtime.is_tool_allowed(name)

    def filter_allowed_tool_names(self, tool_names: list[str]) -> list[str]:
        return self._runtime.filter_allowed_tool_names(tool_names)

    def filter_allowed_tool_definitions(
        self, definitions: list[ToolDefinition]
    ) -> list[ToolDefinition]:
        return self._runtime.filter_allowed_tool_definitions(definitions)

    def tool_source_info(self, name: str) -> object | None:
        return self._runtime.tool_source_info(name)

    def default_active_tool_names(self) -> list[str]:
        return self._runtime.default_active_names()

    def ensure_tool_registry(self) -> WorkspaceToolRegistry:
        if self.tool_registry is None:
            self.tool_registry = WorkspaceToolRegistry()
            self._runtime.set_tool_registry(self.tool_registry)
        return self.tool_registry

    def register_runtime_tool(
        self, tool: object, *, source_info: object | None = None
    ) -> ToolDefinition:
        """Compatibility path; owner-aware live callers use ``bind_runtime_tool``."""

        self.ensure_tool_registry()
        return self._runtime.register_runtime_tool(tool, source_info=source_info)

    def bind_runtime_tool(
        self,
        tool: object,
        *,
        owner: RegistrationOwner,
        source_info: object | None = None,
    ) -> RegistrationLease:
        self.ensure_tool_registry()
        return self._runtime.bind_runtime_tool(
            tool,
            owner=owner,
            source_info=source_info,
        )

    def stage_runtime_tool(
        self,
        tool: object,
        *,
        owner: RegistrationOwner,
        enabled: bool = True,
        source_info: object | None = None,
    ) -> RegistrationLease:
        self.ensure_tool_registry()
        return self._runtime.stage_runtime_tool(
            tool,
            owner=owner,
            enabled=enabled,
            source_info=source_info,
        )

    def adopt_runtime_tool(
        self,
        tool: object,
        *,
        owner: RegistrationOwner,
        source_info: object | None = None,
    ) -> RegistrationLease | None:
        self.ensure_tool_registry()
        return self._runtime.adopt_runtime_tool(
            tool,
            owner=owner,
            source_info=source_info,
        )

    def rebuild_prompt_and_tools_view(self) -> None:
        self._runtime.rebuild_prompt_and_tools_view()

    async def _emit_tool_audit_event(
        self,
        event: Mapping[str, object],
    ) -> None:
        if self.emit_tool_audit_event is not None:
            await self.emit_tool_audit_event(dict(event))


class ToolController(SessionToolController):
    """Deprecated constructor-compatible controller adapter.

    Direct Harness composition uses :class:`SessionToolController` with an
    injected revisioned profile.  Historical callers receive a neutral profile
    derived only from their explicit constructor inputs; no Product defaults
    live in Harness.
    """

    def __post_init__(self) -> None:
        if self.default_tool_profile is None and self.activation_profile is None:
            self.default_tool_profile = DefaultToolProfileSnapshot(
                profile_id="legacy.harness.tools.default",
                profile_revision=0,
                static_default_names=tuple(self.initial_active_tool_names),
                automatic_selection_policy_fingerprint=("legacy.harness.tools.auto.v1"),
                automatic_selection_enabled=self.default_activate_new_tools,
            )
        super().__post_init__()


__all__ = [
    "AgentPort",
    "SessionToolController",
    "ToolActivationProfile",
    "ToolController",
    "create_tool_prompt_rebuilder",
]
