"""Product-neutral session command source composition."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Generic, Protocol, TypeVar

from loushang.harness.capabilities.commands import (
    CommandRuntimeSource,
    SessionCommandRuntime,
)
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAdmissionRecord,
)
from loushang.harness.capabilities.packs import CapabilityPackComposer
from loushang.harness.capabilities.prompt_preflight import (
    PromptPreflightResult,
    SkillBodyLoader,
)
from loushang.harness.commands import (
    CommandCatalog,
    CommandDispatchOutcome,
    ParsedSlashCommand,
    SessionCommandDescriptor,
    normalize_command_name,
    split_slash_command,
)
from loushang.harness.commands.resources import SkillCommandSummary
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.diagnostics.types import DiagnosticDraft
from loushang.harness.extensions.types import ResolvedCommand
from loushang.harness.resources.types import ResourceBundle
from loushang.harness.runtime.registration import (
    RegistrationDisposalResult,
    RegistrationIdentity,
    RegistrationLease,
    RegistrationLeaseState,
    RegistrationOwner,
    RegistrationScope,
    rollback_registration_scope,
)
from loushang.harness.session.capability_composition_inputs import (
    product_contribution_registration_owner,
)
from loushang.harness.session.command_sources import (
    ExtensionCommandProvider,
    ExtensionCommandSourceRuntime,
    ResourceCommandSourceRuntime,
    ResourceSkillBodyAuthority,
)
from loushang.harness.session.commands.catalog import (
    is_standard_session_command,
    list_standard_session_command_descriptors,
)
from loushang.harness.session.commands.execution import (
    StandardSessionCommandPorts,
    complete_standard_session_arguments,
    execute_language_server_command,
    execute_standard_session_command_async,
)
from loushang.harness.session.commands.projection import (
    project_standard_session_command_result,
)
from loushang.harness.session.diagnostics import (
    SessionDiagnosticScope,
    SessionDiagnosticsRuntime,
)

if TYPE_CHECKING:
    from loushang.harness.session.commands.execution import (
        _LanguageServerControl,
        _LanguageServerStatusT,
    )


ResultT = TypeVar("ResultT")


@dataclass(frozen=True)
class CommandExecutionResult:
    """Neutral result envelope for one named session command."""

    invocation_name: str
    result: object | None = None


async def run_session_language_server_command(
    runtime: _LanguageServerControl[_LanguageServerStatusT] | None,
    args: str,
    *,
    command: str,
    disabled_status: Callable[[], _LanguageServerStatusT],
    disabled_message: str,
) -> CommandExecutionResult:
    payload = await execute_language_server_command(
        runtime, args, command=command, disabled_status=disabled_status,
        disabled_message=disabled_message,
    )
    return CommandExecutionResult(invocation_name=command, result=payload)


class SessionCommandStorePort(Protocol):
    def get_header(self) -> object: ...

    def get_leaf_id(self) -> str | None: ...

    def get_cwd(self) -> str: ...


ExtensionRunnerProvider = Callable[[], ExtensionCommandProvider | None]
BuiltinDescriptorProvider = Callable[[], list[SessionCommandDescriptor]]
BuiltinCommandExecutor = Callable[[str, str], Awaitable[ResultT | None]]
BuiltinCommandMatcher = Callable[[str], bool]


@dataclass(frozen=True)
class _RegisteredSessionCommandPack:
    owner: RegistrationOwner
    identity: RegistrationIdentity
    descriptors: tuple[SessionCommandDescriptor, ...]


class SessionCommandGenerationRegistry:
    """Owner-scoped, generation-atomic standard Command publication."""

    def __init__(self) -> None:
        self._staged: dict[str, _RegisteredSessionCommandPack] = {}
        self._active: dict[str, _RegisteredSessionCommandPack] = {}
        # None permanently closes the pre-registration observation window.
        self._pending_tools: bool | None = False

    def select_standard_tools(self) -> None:
        if self._pending_tools is False:
            self._pending_tools = True

    @property
    def tools_pending(self) -> bool:
        return self._pending_tools is True

    def stage_standard_pack_scope(
        self,
        admission: OwnerContributionAdmissionRecord,
        *,
        scope_id: str,
        pack_id: str,
        expected_names: tuple[str, ...],
        label: str,
    ) -> RegistrationScope:
        """Stage the identified standard Command catalog for an admitted owner."""
        self._pending_tools = None
        descriptors = tuple(list_standard_session_command_descriptors())
        if tuple(sorted(item.name for item in descriptors)) != expected_names:
            raise RuntimeError(f"{label} catalog changed admitted identities")
        owner = product_contribution_registration_owner(admission, scope_id)
        scope = RegistrationScope(owner)
        try:
            scope.add(self.stage_pack(descriptors, owner=owner, pack_id=pack_id))
        except BaseException as error:
            rollback_registration_scope(
                scope, error, incomplete_note=f"{label} rollback remains incomplete"
            )
            raise
        return scope

    def stage_pack(
        self,
        descriptors: Sequence[SessionCommandDescriptor],
        *,
        owner: RegistrationOwner,
        pack_id: str,
    ) -> RegistrationLease:
        self._pending_tools = None
        values = tuple(descriptors)
        if not isinstance(owner, RegistrationOwner):
            raise TypeError("Command generation owner is invalid")
        if not isinstance(pack_id, str) or not pack_id.strip():
            raise ValueError("Command generation pack id is invalid")
        if not values:
            raise ValueError("Command generation pack must not be empty")
        if any(not isinstance(item, SessionCommandDescriptor) for item in values):
            raise TypeError("Command generation descriptors are invalid")
        names = tuple(normalize_command_name(item.name) for item in values)
        if len(names) != len(set(names)):
            raise ValueError("Command generation descriptors must be unique")
        identity = RegistrationIdentity.create(
            surface="session_command_pack",
            public_key=pack_id,
        )
        registration_id = identity.registration_id
        record = _RegisteredSessionCommandPack(
            owner=owner,
            identity=identity,
            descriptors=values,
        )
        self._staged[registration_id] = record

        def activate() -> None:
            current = self._staged.get(registration_id)
            if current is not record:
                raise RuntimeError("Staged Command generation is unavailable")
            existing_names = {
                normalize_command_name(descriptor.name)
                for active in self._active.values()
                if active.identity.public_key != pack_id
                for descriptor in active.descriptors
            }
            if set(names).intersection(existing_names):
                raise ValueError("Command generation conflicts with an active pack")
            if any(
                active.identity.public_key == pack_id
                for active in self._active.values()
            ):
                raise ValueError("Command generation pack is already active")
            self._staged.pop(registration_id)
            self._active[registration_id] = record

        def deactivate() -> None:
            current = self._active.get(registration_id)
            if current is not record:
                raise RuntimeError("Active Command generation is unavailable")
            self._active.pop(registration_id)
            self._staged[registration_id] = record

        def remove() -> RegistrationDisposalResult:
            removed = self._active.pop(registration_id, None)
            if removed is None:
                removed = self._staged.pop(registration_id, None)
            return RegistrationDisposalResult(
                state="removed" if removed is not None else "already_removed"
            )

        return RegistrationLease(
            owner=owner,
            identity=identity,
            activate=activate,
            deactivate=deactivate,
            dispose=remove,
            rollback=remove,
        )

    def list_descriptors(self) -> list[SessionCommandDescriptor]:
        return [
            descriptor
            for pack in self._active.values()
            for descriptor in pack.descriptors
        ]

    def contains(self, name: str) -> bool:
        normalized = normalize_command_name(name)
        return any(
            normalize_command_name(descriptor.name) == normalized
            for descriptor in self.list_descriptors()
        )

    @property
    def registration_inventory(
        self,
    ) -> tuple[
        tuple[RegistrationOwner, RegistrationIdentity, RegistrationLeaseState], ...
    ]:
        return tuple(
            (pack.owner, pack.identity, "active") for pack in self._active.values()
        )


@dataclass
class SessionCommandController(Generic[ResultT]):
    """Compose builtin, extension, and resource command sources.

    The controller deliberately accepts Product callbacks for builtin command
    definitions and result shaping. The source lifecycle, diagnostics routing,
    preflight behavior, and command runtime remain shared.
    """

    session_manager: SessionCommandStorePort
    get_extension_runner: ExtensionRunnerProvider
    get_resource_bundle: Callable[[], ResourceBundle | None]
    get_diagnostics_service: Callable[[], DiagnosticsService | None]
    result_factory: Callable[[str, object | None], ResultT]
    extension_result_factory: Callable[[ResolvedCommand], ResultT]
    builtin_descriptors: BuiltinDescriptorProvider = lambda: []
    builtin_executor: BuiltinCommandExecutor[ResultT] | None = None
    builtin_matcher: BuiltinCommandMatcher = lambda _name: False
    diagnostics_runtime: SessionDiagnosticsRuntime | None = None
    pack_composer: CapabilityPackComposer = field(
        default_factory=CapabilityPackComposer
    )
    get_effective_skills: Callable[[], Sequence[SkillCommandSummary] | None] | None = (
        None
    )
    get_skill_body_loader: Callable[[], SkillBodyLoader | None] | None = None
    skill_body_authority: ResourceSkillBodyAuthority | None = None
    _runtime: SessionCommandRuntime[SessionCommandDescriptor, ResultT] = field(
        init=False,
        repr=False,
    )
    _extension_source: ExtensionCommandSourceRuntime[ResultT] = field(
        init=False,
        repr=False,
    )
    _resource_source: ResourceCommandSourceRuntime[ResultT] = field(
        init=False,
        repr=False,
    )
    _diagnostics_runtime: SessionDiagnosticsRuntime = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._diagnostics_runtime = (
            self.diagnostics_runtime
            or SessionDiagnosticsRuntime(
                diagnostics_service=self.get_diagnostics_service(),
                get_scope=lambda: SessionDiagnosticScope(
                    session_id=self._conversation_id(),
                    entry_id=self.session_manager.get_leaf_id(),
                ),
                get_extension_diagnostics=lambda: None,
            )
        )
        self._extension_source = ExtensionCommandSourceRuntime(
            get_provider=self.get_extension_runner,
            get_cwd=self.session_manager.get_cwd,
            result_factory=self.extension_result_factory,
            record_error=lambda command, exc: (
                self._diagnostics_runtime.record_extension_command_error(
                    command=command,
                    exc=exc,
                )
            ),
        )
        self._resource_source = ResourceCommandSourceRuntime(
            get_resource_bundle=self.get_resource_bundle,
            record_diagnostics=self._diagnostics_runtime.record_preflight_diagnostics,
            record_command_not_found=self._diagnostics_runtime.record_command_not_found,
            result_factory=lambda invocation_name, source, text: self.result_factory(
                invocation_name,
                {"source": source, "text": text},
            ),
            get_effective_skills=self.get_effective_skills,
            get_skill_body_loader=self.get_skill_body_loader,
            skill_body_authority=self.skill_body_authority,
        )
        self._runtime = SessionCommandRuntime(
            sources=(
                CommandRuntimeSource(
                    pack_id="harness.standard-session-commands",
                    source="product",
                    descriptor_priority=300,
                    handler_priority=200,
                    list_descriptors=self.builtin_descriptors,
                    handler_name="standard-session",
                    handler=self._dispatch_builtin_command,
                ),
                CommandRuntimeSource(
                    pack_id="extension.commands",
                    source="extension",
                    descriptor_priority=200,
                    handler_priority=300,
                    list_descriptors=self._extension_descriptors,
                    handler_name="extension",
                    handler=self._extension_source.dispatch,
                ),
                CommandRuntimeSource(
                    pack_id="resource.commands",
                    source="product",
                    descriptor_priority=100,
                    handler_priority=100,
                    list_descriptors=self._resource_source.list_descriptors,
                    handler_name="resource",
                    handler=self._resource_source.dispatch_async,
                ),
            ),
            pack_composer=self.pack_composer,
        )

    def _extension_descriptors(self) -> list[SessionCommandDescriptor]:
        # Wrapping only collisions preserves the displayed order of unrelated
        # commands while matching the extension-first dispatch contract.
        builtins = {item.effective_invocation_name: item for item in self.builtin_descriptors()}
        result = []
        for item in self._extension_source.list_descriptors():
            builtin = builtins.get(item.effective_invocation_name)
            if builtin is not None and item.precedence <= builtin.precedence:
                item = replace(item, precedence=builtin.precedence + 1)
            result.append(item)
        return result

    def list_commands(self) -> list[SessionCommandDescriptor]:
        return self._runtime.list_commands()

    async def execute_command_async(
        self, invocation_name: str, args: str
    ) -> ResultT | None:
        normalized_name = normalize_command_name(invocation_name)
        if (
            normalized_name.startswith("skill:")
            and self._resource_source.has_skill_body_loader()
        ):
            return await self._resource_source.execute_async(normalized_name, args)
        return await self._runtime.execute(invocation_name, args)

    async def dispatch_command_async(
        self, invocation_name: str, args: str
    ) -> CommandDispatchOutcome[ResultT]:
        """Preserve command failure separately from its legacy result envelope."""
        return await self._runtime.dispatch(invocation_name, args)

    async def _dispatch_builtin_command(
        self,
        invocation: ParsedSlashCommand,
    ) -> CommandDispatchOutcome[ResultT]:
        result = await self.execute_builtin_command_async(
            invocation.name,
            invocation.args,
        )
        if result is None:
            return CommandDispatchOutcome.unhandled()
        return CommandDispatchOutcome.handled_result(result)

    def pending_tool_reader(
        self,
    ) -> Callable[[], Awaitable[CommandExecutionResult | None]] | None:
        """Offer an optional status read without matching an unpublished builtin."""
        return None

    async def execute_builtin_command_async(
        self, invocation_name: str, args: str
    ) -> ResultT | None:
        if self.builtin_executor is None or not self.builtin_matcher(invocation_name):
            return None
        return await self.builtin_executor(invocation_name, args)

    def execute_resource_command(
        self, invocation_name: str, args: str
    ) -> ResultT | None:
        return self._resource_source.execute(invocation_name, args)

    def record_command_not_found(self, invocation_name: str, args: str) -> None:
        self._diagnostics_runtime.record_command_not_found(invocation_name, args)

    async def get_command_argument_completions(
        self, invocation_name: str, prefix: str
    ) -> list[object] | None:
        return await self._extension_source.get_argument_completions(
            invocation_name,
            prefix,
        )

    def extract_extension_command_invocation(
        self, user_input: str
    ) -> tuple[str, str] | None:
        return self._extension_source.extract_invocation(user_input)

    def extract_builtin_command_invocation(
        self, user_input: str
    ) -> tuple[str, str] | None:
        if self.builtin_executor is None:
            return None
        parsed = split_slash_command(user_input)
        if parsed is None or not self.builtin_matcher(parsed[0]):
            return None
        return parsed

    def raise_if_queued_extension_command(self, user_input: str) -> None:
        command = self.extract_extension_command_invocation(user_input)
        if command is not None:
            invocation_name, _args = command
            raise RuntimeError(
                f'Extension command "/{invocation_name}" cannot be queued. '
                "Use prompt() or execute the command when not streaming."
            )

    def preflight_user_input(
        self, user_input: str, *, allow_extension_commands: bool = True
    ) -> PromptPreflightResult:
        del allow_extension_commands
        return self._resource_source.preflight_user_input(user_input)

    async def preflight_user_input_async(
        self, user_input: str, *, allow_extension_commands: bool = True
    ) -> PromptPreflightResult:
        resource_command = split_slash_command(user_input)
        if (
            resource_command is not None
            and resource_command[0].startswith("skill:")
            and self._resource_source.has_skill_body_loader()
        ):
            return await self._resource_source.preflight_user_input_async(user_input)
        if allow_extension_commands:
            for command in (
                self.extract_extension_command_invocation(user_input),
                self.extract_builtin_command_invocation(user_input),
            ):
                if command is not None:
                    invocation_name, args = command
                    await self.execute_command_async(invocation_name, args)
                    return PromptPreflightResult(text=user_input, consumed=True)
        return await self._resource_source.preflight_user_input_async(user_input)

    def record_preflight_diagnostics(
        self, diagnostics: tuple[DiagnosticDraft, ...]
    ) -> None:
        self._diagnostics_runtime.record_preflight_diagnostics(diagnostics)

    def record_extension_command_error(
        self, *, command: ResolvedCommand, exc: BaseException
    ) -> None:
        self._diagnostics_runtime.record_extension_command_error(
            command=command,
            exc=exc,
        )

    def _conversation_id(self) -> str:
        header = self.session_manager.get_header()
        conversation_id = getattr(header, "conversation_id", None)
        if not isinstance(conversation_id, str):
            raise TypeError("session header must expose a conversation_id")
        return conversation_id


class StandardSessionCommandController(
    SessionCommandController[CommandExecutionResult]
):
    """Bind the standard session command pack to shared command sources."""

    def __init__(
        self,
        *,
        session_manager: SessionCommandStorePort,
        get_extension_runner: ExtensionRunnerProvider,
        get_resource_bundle: Callable[[], ResourceBundle | None],
        get_diagnostics_service: Callable[[], DiagnosticsService | None],
        standard_ports: StandardSessionCommandPorts | None = None,
        registered_tools: Callable[[], Sequence[object]] | None = None,
        command_generations: SessionCommandGenerationRegistry | None = None,
        diagnostics_runtime: SessionDiagnosticsRuntime | None = None,
        pack_composer: CapabilityPackComposer | None = None,
        get_effective_skills: (
            Callable[[], Sequence[SkillCommandSummary] | None] | None
        ) = None,
        get_skill_body_loader: Callable[[], SkillBodyLoader | None] | None = None,
        skill_body_authority: ResourceSkillBodyAuthority | None = None,
    ) -> None:
        self._standard_ports = standard_ports
        self._command_generations = command_generations
        self._registered_tools = registered_tools
        super().__init__(
            session_manager=session_manager,
            get_extension_runner=get_extension_runner,
            get_resource_bundle=get_resource_bundle,
            get_diagnostics_service=get_diagnostics_service,
            result_factory=lambda invocation_name, result: CommandExecutionResult(
                invocation_name=invocation_name,
                result=result,
            ),
            extension_result_factory=lambda command: CommandExecutionResult(
                invocation_name=command.invocation_name,
                result=None,
            ),
            builtin_descriptors=(
                command_generations.list_descriptors
                if command_generations is not None
                else (
                    list_standard_session_command_descriptors
                    if standard_ports is not None
                    else (lambda: [])
                )
            ),
            builtin_executor=(
                (
                    lambda invocation_name, args: _execute_standard_command(
                        invocation_name,
                        args,
                        standard_ports,
                    )
                )
                if standard_ports is not None
                else None
            ),
            builtin_matcher=(
                command_generations.contains
                if command_generations is not None
                else is_standard_session_command
            ),
            diagnostics_runtime=diagnostics_runtime,
            pack_composer=pack_composer or CapabilityPackComposer(),
            get_effective_skills=get_effective_skills,
            get_skill_body_loader=get_skill_body_loader,
            skill_body_authority=skill_body_authority,
        )


    def pending_tool_reader(
        self,
    ) -> Callable[[], Awaitable[CommandExecutionResult | None]] | None:
        if (
            self._command_generations is None
            or not self._command_generations.tools_pending
            or self._registered_tools is None
            or self._standard_ports is None
            or self._standard_ports.get_active_tool_names is None
            or self._standard_ports.is_tool_allowed is None
        ):
            return None
        return self._read_pending_tools

    async def _read_pending_tools(self) -> CommandExecutionResult | None:
        ports = self._standard_ports
        if ports is None or self.pending_tool_reader() is None:
            return None
        # Exclude dormant declarations and all mutation/activation callbacks.
        return await _execute_standard_command(
            "tools", "", StandardSessionCommandPorts(
                get_all_tools=self._registered_tools,
                get_active_tool_names=ports.get_active_tool_names,
                is_tool_allowed=ports.is_tool_allowed,
            ),
        )

    async def get_command_argument_completions(
        self, invocation_name: str, prefix: str,
    ) -> list[object] | None:
        descriptor = CommandCatalog(self.list_commands()).lookup(invocation_name)
        if descriptor is not None and descriptor.source == "builtin" and self._standard_ports is not None:
            return [
                {"value": value, "label": value.strip()}
                for value in complete_standard_session_arguments(
                    descriptor.effective_invocation_name, prefix, self._standard_ports,
                )
            ]
        return await super().get_command_argument_completions(invocation_name, prefix)


async def _execute_standard_command(
    invocation_name: str,
    args: str,
    ports: StandardSessionCommandPorts | None,
) -> CommandExecutionResult | None:
    if ports is None:
        return None
    result = await execute_standard_session_command_async(
        invocation_name,
        args,
        ports,
    )
    if result is None:
        return None
    return CommandExecutionResult(
        invocation_name=invocation_name,
        result=project_standard_session_command_result(result),
    )


__all__ = [
    "BuiltinCommandExecutor",
    "BuiltinCommandMatcher",
    "BuiltinDescriptorProvider",
    "SessionCommandController",
    "SessionCommandGenerationRegistry",
    "SessionCommandStorePort",
    "StandardSessionCommandController",
]
