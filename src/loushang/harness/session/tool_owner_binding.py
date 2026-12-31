"""Bind admitted Tool and Command packs to the Session generation lifecycle."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import partial
from typing import TYPE_CHECKING, Any, ClassVar, Generic, Protocol, Self, TypeVar, cast

from loushang.harness.capabilities.component_host import (
    CapabilityComponentAdmissionStart,
)
from loushang.harness.capabilities.contracts import (
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAdmissionRecord,
)
from loushang.harness.capabilities.deferred_slot import (
    DeferredCapabilityDeclaration,
    DeferredCapabilitySlot,
    PreparedDeferredCapability,
)
from loushang.harness.capabilities.graph_binding import RuntimeCapabilityGraphBinder
from loushang.harness.capabilities.graph_planning import (
    CapabilityGraphPlanRequest,
    RuntimeCapabilityGraphPlanner,
)
from loushang.harness.capabilities.graph_runtime import (
    CapabilityFacetSet,
    RuntimeCapabilityGraphRuntime,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.capabilities.workspace_contracts import (
    WORKSPACE_CAPABILITY_DEFINITION,
    WORKSPACE_EDIT_FACET,
    WORKSPACE_LIST_FACET,
    WORKSPACE_PROCESS_LAUNCH_FACET,
    WORKSPACE_READ_FACET,
    WORKSPACE_SEARCH_FACET,
    WORKSPACE_SESSION_COMPOSITION_REQUIREMENT,
    WORKSPACE_WRITE_FACET,
)
from loushang.harness.commands import SessionCommandDescriptor
from loushang.harness.config.agent import CapabilityMountMode
from loushang.harness.resources.source import SourceInfo
from loushang.harness.runtime._owned_tasks import _run_owned_sync
from loushang.harness.runtime.registration import (
    OwnerGenerationRetirementReceipt,
    RegistrationLease,
    RegistrationOwner,
    RegistrationScope,
    rollback_registration_scope,
)
from loushang.harness.session.command_controller import CommandExecutionResult
from loushang.harness.tools.core import ToolDefinition, project_tool_definition
from loushang.harness.tools.workspace.bash import BashOperations
from loushang.harness.tools.workspace.factory import ToolsOptions, WorkspaceToolProfile
from loushang.harness.tools.workspace.selection import (
    create_builtin_workspace_tool_definitions,
)
from loushang.harness.workspace.exec import AuthorizedProcessExecBackend, ExecService
from loushang.harness.workspace.generation_bindings import GenerationBoundOperationSet
from loushang.harness.workspace.operations import (
    EditOperations,
    FindOperations,
    GrepOperations,
    LsOperations,
    ReadOperations,
    WriteOperations,
)
from loushang.harness.workspace.process import AuthorizedProcessLauncher
from loushang.harness.workspace.process._lsp_status import (
    LspSessionStatus,
    disabled_lsp_session_status,
)

from .capability_composition_inputs import (
    PreparedSessionCapabilityComponent,
    RegistrationScopeGeneration,
    SessionCapabilityComponentRequest,
    SessionCapabilityConsumerCapture,
    SessionCapabilityOwnerAdmissionStart,
    SessionCapabilityOwnerAuthorityGate,
    SessionCapabilityOwnerGenerationBinding,
    SessionCapabilityOwnerGenerationStagingError,
    StagedSessionCapabilityOwnerGeneration,
    bind_owner_registration_scope,
    capture_owner_generation_receipts,
    commit_session_capability_owner_generations,
    dispose_session_capability_owner_generations,
    product_contribution_registration_owner,
    stage_session_capability_owner_generations,
)
from .command_controller import SessionCommandGenerationRegistry
from .plugin_lifecycle._composition_cleanup import _PublishedCapabilityComposition

if TYPE_CHECKING:
    from loushang.harness.diagnostics.service import DiagnosticsService
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeBindingV1,
    )
    from loushang.harness.session._startup.publication import (
        CatalogPreparedSessionPlugins,
    )
    from loushang.harness.session.product_composition_assembly import (
        ProductPluginCompositionAssembly,
        StoreBaseSessionCompilation,
        _PreparedBasePluginComposition,
    )
    from loushang.harness.workspace.process._lsp_runtime import CodingLspSessionAccess

    from .agent_product import AgentProductSession


class SessionToolRegistrationPort(Protocol):
    def stage_runtime_tool(
        self,
        tool: object,
        *,
        owner: RegistrationOwner,
        enabled: bool = True,
        source_info: object | None = None,
    ) -> RegistrationLease: ...


@dataclass(slots=True)
class DeferredToolRegistrationSlot:
    """Bind the original controller once after Session construction."""

    label: ClassVar[str] = "Session Tool"
    _port: SessionToolRegistrationPort | None = field(
        default=None, init=False, repr=False
    )

    def bind(self, port: SessionToolRegistrationPort) -> None:
        if self._port is not None:
            raise RuntimeError(f"{self.label} registration is already bound")
        if not callable(getattr(port, "stage_runtime_tool", None)):
            raise TypeError(f"{self.label} registration port is invalid")
        self._port = port

    def stage_runtime_tool(
        self,
        tool: object,
        *,
        owner: RegistrationOwner,
        enabled: bool = True,
        source_info: object | None = None,
    ) -> RegistrationLease:
        port = self._port
        if port is None:
            raise RuntimeError(f"{self.label} registration is not yet bound")
        return port.stage_runtime_tool(
            tool, owner=owner, enabled=enabled, source_info=source_info
        )


class _PreparedCapabilityToolOwners(Protocol):
    def tool_owner_for(self, plugin_id: str) -> object | None: ...


_PackOwnerT = TypeVar("_PackOwnerT", bound="ReservedToolPackOwner", covariant=True)


@dataclass(frozen=True, slots=True)
class SessionCapabilityToolPack(Generic[_PackOwnerT]):
    """Product requirements for one prepared Tool owner and its Session slot."""

    owner_type: type[_PackOwnerT]
    slot_type: type[DeferredToolRegistrationSlot]
    plugin_label: str


PreparedCapabilityToolPacks = Mapping[
    str, tuple["ReservedToolPackOwner", type[DeferredToolRegistrationSlot]]
]


def select_prepared_capability_tool_packs(
    assembly: _PreparedCapabilityToolOwners | None,
    packs: Mapping[str, SessionCapabilityToolPack[ReservedToolPackOwner]],
) -> dict[str, tuple[ReservedToolPackOwner, type[DeferredToolRegistrationSlot]]]:
    """Select admitted Tool owners in Product registration order."""
    selected: dict[str, tuple[ReservedToolPackOwner, type[DeferredToolRegistrationSlot]]] = {}
    if assembly is None:
        return selected
    for plugin_id in packs:
        owner = assembly.tool_owner_for(plugin_id)
        if owner is None:
            continue
        pack = packs[plugin_id]
        if not isinstance(owner, pack.owner_type):
            raise TypeError(f"{pack.plugin_label} Plugin selected an invalid Tool owner")
        selected[plugin_id] = (owner, pack.slot_type)
    return selected


@dataclass(frozen=True, slots=True)
class PreparedOwnerBindings:
    generations: tuple[SessionCapabilityOwnerGenerationBinding, ...]
    command_registry: SessionCommandGenerationRegistry | None
    tool_slots: tuple[DeferredToolRegistrationSlot, ...]

    def bind_tool_slots(self, controller: Callable[[], SessionToolRegistrationPort]) -> None:
        for slot in self.tool_slots:
            slot.bind(controller())


_ToolOwnerBinding = tuple[
    Callable[[DeferredToolRegistrationSlot], SessionCapabilityOwnerGenerationBinding],
    type[DeferredToolRegistrationSlot],
]


def prepare_session_owner_bindings(
    *,
    require_command_registry: bool,
    base_tool: _ToolOwnerBinding | None,
    base_command: Callable[
        [SessionCommandGenerationRegistry], SessionCapabilityOwnerGenerationBinding
    ] | None,
    capability_tools: tuple[_ToolOwnerBinding, ...],
) -> PreparedOwnerBindings:
    """Prepare exact generation bindings before any Session registration is published."""
    command_registry = (
        SessionCommandGenerationRegistry() if require_command_registry else None
    )
    generations: list[SessionCapabilityOwnerGenerationBinding] = []
    base_slot = None
    if base_tool is not None:
        bind, slot_type = base_tool
        base_slot = slot_type()
        generations.append(bind(base_slot))
    if base_command is not None:
        assert command_registry is not None
        generations.append(base_command(command_registry))

    slots: list[DeferredToolRegistrationSlot] = []
    for bind, slot_type in capability_tools:
        slot = slot_type()
        generations.append(bind(slot))
        slots.append(slot)
    if base_slot is not None:
        slots.append(base_slot)
    return PreparedOwnerBindings(tuple(generations), command_registry, tuple(slots))


class _BaseOwnerPacks(Protocol):
    @property
    def tool(self) -> WorkspaceToolPackOwner | None: ...
    @property
    def command(self) -> StandardCommandPackOwner | None: ...


class _RegistrationPluginAssembly(Protocol):
    @property
    def plugin_assembly(self) -> ProductPluginCompositionAssembly: ...


class _BindBasePacks(Protocol):
    def __call__(
        self, base: _PreparedBasePluginComposition[Any] | StoreBaseSessionCompilation[Any], /, *,
        published: ProductPluginCompositionAssembly | None,
        clock: Callable[[], int], tool_options: ToolsOptions,
    ) -> _BaseOwnerPacks: ...


def prepare_catalog_owner_bindings(
    *,
    plugins: CatalogPreparedSessionPlugins[Any, Any, Any, Any, Any, Any, Any],
    has_catalog_bootstrap: bool,
    bind_base_packs: _BindBasePacks,
    base_slot: type[DeferredToolRegistrationSlot],
    capability_packs: PreparedCapabilityToolPacks,
    settings: object | None,
    diagnostics: DiagnosticsService | None,
    product_label: str,
) -> PreparedOwnerBindings:
    """Prepare the selected base and Capability registrations for one Session."""
    legacy_base = plugins.primary
    legacy_session: _RegistrationPluginAssembly | None = plugins.legacy
    capabilities: _RegistrationPluginAssembly | None = plugins.capabilities
    product_base: StoreBaseSessionCompilation[Any] | None = (
        plugins.base.compilation if plugins.base is not None else None
    )
    plugin_assembly = (
        capabilities.plugin_assembly if capabilities is not None
        else legacy_session.plugin_assembly if legacy_session is not None else None
    )
    base = product_base if product_base is not None else legacy_base
    owners = None
    if base is not None:
        clock = plugins.clock
        if clock is None or (product_base is None and plugin_assembly is None):
            raise ValueError(f"{product_label} base owner inputs are unavailable")
        options = ToolsOptions.for_session_owner(
            settings, diagnostics_service=diagnostics, host_environment=base.host_environment,
        )
        owners = bind_base_packs(
            base, published=plugin_assembly, clock=clock, tool_options=options,
        )
    return prepare_session_owner_bindings(
        require_command_registry=has_catalog_bootstrap or owners is not None,
        base_tool=(
            (owners.tool.bind, base_slot) if owners is not None and owners.tool is not None else None
        ),
        base_command=owners.command.bind if owners is not None and owners.command is not None else None,
        capability_tools=tuple(
            (owner.bind, slot) for owner, slot in capability_packs.values()
        ),
    )


@dataclass(frozen=True, slots=True)
class _ToolPackSourceInfo:
    plugin_id: str
    contribution_id: str
    admission_fingerprint: str


class ToolPackBindingInputs(Protocol):
    """Read the original mutable fields at their original lifecycle points."""

    @property
    def admission(self) -> OwnerContributionAdmissionRecord: ...

    @property
    def scope_id(self) -> str: ...

    @property
    def mode(self) -> CapabilityMountMode: ...


def bind_admitted_tool_pack(
    inputs: ToolPackBindingInputs,
    authority_gate: SessionCapabilityOwnerAuthorityGate,
    *,
    registration: SessionToolRegistrationPort,
    definitions_from_captures: Callable[
        [tuple[SessionCapabilityConsumerCapture, ...]], tuple[ToolDefinition, ...]
    ],
    generation_family: object,
    label: str,
    disposal_error: Callable[[], Exception],
) -> SessionCapabilityOwnerGenerationBinding:
    """Wire one already-admitted pack; the Graph still drives its lifecycle."""
    bound_admission = inputs.admission

    def stage(
        captures: tuple[SessionCapabilityConsumerCapture, ...],
    ) -> RegistrationScopeGeneration:
        definitions = tuple(definitions_from_captures(captures))
        admission = inputs.admission
        owner = product_contribution_registration_owner(admission, inputs.scope_id)
        scope = RegistrationScope(owner)
        source_info = _ToolPackSourceInfo(
            admission.plugin_id, admission.contribution_id, admission.fingerprint
        )
        try:
            for definition in definitions:
                scope.add(
                    registration.stage_runtime_tool(
                        definition,
                        owner=owner,
                        enabled=inputs.mode == "always",
                        source_info=source_info,
                    )
                )
        except BaseException as error:
            rollback_registration_scope(
                scope, error, incomplete_note=f"{label} staging rollback remains incomplete"
            )
            raise
        return RegistrationScopeGeneration(scope, generation_family)

    return bind_owner_registration_scope(
        bound_admission,
        authority_gate,
        stage=stage,
        generation_family=generation_family,
        label=label,
        disposal_error=disposal_error,
        retirement_contribution_id=lambda: inputs.admission.contribution_id,
    )


def _require_tool_consumer(
    captures: tuple[SessionCapabilityConsumerCapture, ...],
    admission: OwnerContributionAdmissionRecord,
    requirement: CapabilityRequirement,
    *,
    label: str,
    invalid_capture_type_error: bool = True,
) -> SessionCapabilityConsumerCapture:
    if len(captures) != 1:
        raise ValueError(f"{label} owner requires one Consumer capture")
    [capture] = captures
    if not isinstance(capture, SessionCapabilityConsumerCapture):
        if invalid_capture_type_error:
            raise TypeError(f"{label} owner Consumer capture is invalid")
        raise ValueError(f"{label} owner received another Consumer")
    if (
        capture.entry.admission_fingerprint != admission.fingerprint
        or capture.entry.requirement != requirement
    ):
        raise ValueError(f"{label} owner received another Consumer")
    return capture


def workspace_options_from_capture(
    options: ToolsOptions,
    capture: SessionCapabilityConsumerCapture,
    *,
    label: str,
    stale_message: str,
) -> tuple[ToolsOptions, GenerationBoundOperationSet]:
    """Capture the admitted facets into one revocable workspace binding."""
    facets = capture.facets
    launcher = facets.require(WORKSPACE_PROCESS_LAUNCH_FACET)
    if not callable(getattr(launcher, "start", None)):
        raise TypeError(f"{label} process facet is invalid")
    process_operations = ExecService(
        backend=AuthorizedProcessExecBackend(cast(AuthorizedProcessLauncher, launcher))
    )
    operation_set = GenerationBoundOperationSet(
        {
            "process": process_operations,
            "read": facets.require(WORKSPACE_READ_FACET),
            "list": facets.require(WORKSPACE_LIST_FACET),
            "search": facets.require(WORKSPACE_SEARCH_FACET),
            "write": facets.require(WORKSPACE_WRITE_FACET),
            "edit": facets.require(WORKSPACE_EDIT_FACET),
        },
        stale_message=stale_message,
    )
    return replace(
        options,
        exec_service=None,
        bash_operations=cast(BashOperations, operation_set.capture("process")),
        shell_operations=cast(BashOperations, operation_set.capture("process")),
        read_operations=cast(ReadOperations, operation_set.capture("read")),
        ls_operations=cast(LsOperations, operation_set.capture("list")),
        find_operations=cast(FindOperations, operation_set.capture("search")),
        grep_operations=cast(GrepOperations, operation_set.capture("search")),
        write_operations=cast(WriteOperations, operation_set.capture("write")),
        edit_operations=cast(EditOperations, operation_set.capture("edit")),
    ), operation_set


class _PackOwnerBoundState(Protocol):
    _bound: bool


def _claim_tool_registration(
    state: _PackOwnerBoundState, registration: SessionToolRegistrationPort, *, label: str
) -> None:
    if state._bound:
        raise RuntimeError(f"{label} owner was already bound")
    if not callable(getattr(registration, "stage_runtime_tool", None)):
        raise TypeError(f"{label} owner registration port is invalid")
    state._bound = True


def require_reserved_owner_admission(
    admission: OwnerContributionAdmissionRecord,
    *,
    owner_id: str,
    plugin_id: str,
    kind: str,
    contribution_id: str,
    collection_id: str,
    identities: tuple[str, ...],
    requirements: tuple[CapabilityRequirement, ...],
    label: str,
) -> None:
    if not isinstance(admission, OwnerContributionAdmissionRecord):
        raise TypeError(f"{label} owner requires an exact admission")
    if (
        admission.owner_id != owner_id
        or admission.contribution_kind != kind
        or admission.plugin_id != plugin_id
        or admission.contribution_id != contribution_id
        or admission.candidate.contribution.collection_id != collection_id
        or admission.admitted_identities != identities
        or admission.requirements != requirements
    ):
        raise ValueError(f"{label} owner admission is not the reserved pack")


def require_owner_scope(
    admission: OwnerContributionAdmissionRecord, scope_id: str, *, label: str
) -> None:
    if not isinstance(scope_id, str) or not scope_id.strip():
        raise ValueError(f"{label} owner scope id must not be empty")
    if admission.candidate.scope_id != scope_id:
        raise ValueError(f"{label} owner scope does not match admission")


@dataclass(frozen=True, slots=True, kw_only=True)
class _StandardPackSpec:
    """Product facts checked against independent Session admission evidence."""

    owner_id: str
    plugin_id: str
    catalog_id: str
    label: str
    generation_family: object
    disposal_error: Callable[[], Exception]


@dataclass(frozen=True, slots=True, kw_only=True)
class StandardCommandPackSpec(_StandardPackSpec):
    contribution_id: str
    command_names: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkspaceToolPackSpec(_StandardPackSpec):
    tool_packs: Mapping[str, tuple[str, ...]]
    tool_profile: WorkspaceToolProfile


class _StandardPackOwner:
    """Use one authority and retirement contract for standard Session packs."""

    __slots__ = ()
    admission: OwnerContributionAdmissionRecord
    authority_gate: SessionCapabilityOwnerAuthorityGate
    scope_id: str
    _bound: bool
    spec: ClassVar[_StandardPackSpec]

    def _require_authority(self) -> None:
        if not isinstance(self.authority_gate, SessionCapabilityOwnerAuthorityGate):
            raise TypeError(f"{self.spec.label} owner requires an authority gate")
        require_owner_scope(self.admission, self.scope_id, label=self.spec.label)

    def _bind_scope(
        self,
        stage: Callable[
            [tuple[SessionCapabilityConsumerCapture, ...]], RegistrationScopeGeneration
        ],
        *,
        label: str,
    ) -> SessionCapabilityOwnerGenerationBinding:
        return bind_owner_registration_scope(
            self.admission,
            self.authority_gate,
            stage=stage,
            generation_family=self.spec.generation_family,
            label=self.spec.label,
            disposal_label=label,
            disposal_error=self.spec.disposal_error,
            inactive_retirement_message=f"{self.spec.label} retirement evidence requires a live generation",
        )


@dataclass(slots=True)
class StandardCommandPackOwner(_StandardPackOwner):
    """Stage the shared standard Command catalog for an exact Product admission."""

    admission: OwnerContributionAdmissionRecord
    authority_gate: SessionCapabilityOwnerAuthorityGate = field(repr=False)
    scope_id: str
    _bound: bool = field(default=False, init=False, repr=False)
    spec: ClassVar[StandardCommandPackSpec]

    def __post_init__(self) -> None:
        require_reserved_owner_admission(
            self.admission,
            owner_id=self.spec.owner_id,
            plugin_id=self.spec.plugin_id,
            kind="command_pack",
            contribution_id=self.spec.contribution_id,
            collection_id=self.spec.catalog_id,
            identities=self.spec.command_names,
            requirements=(),
            label=self.spec.label,
        )
        self._require_authority()

    def bind(
        self, registry: SessionCommandGenerationRegistry
    ) -> SessionCapabilityOwnerGenerationBinding:
        label = f"{self.spec.label} Command"
        if self._bound:
            raise RuntimeError(f"{label} owner was already bound")
        if not isinstance(registry, SessionCommandGenerationRegistry):
            raise TypeError(f"{label} registration port is invalid")
        self._bound = True
        binding = self._bind_scope(partial(self._stage, registry=registry), label=label)
        if "tools" in self.spec.command_names:
            registry.select_standard_tools()
        return binding

    def _stage(
        self,
        captures: tuple[SessionCapabilityConsumerCapture, ...],
        *,
        registry: SessionCommandGenerationRegistry,
    ) -> RegistrationScopeGeneration:
        label = f"{self.spec.label} Command"
        if captures:
            raise ValueError(f"{label} owner declares no Consumers")
        scope = registry.stage_standard_pack_scope(
            self.admission,
            scope_id=self.scope_id,
            pack_id=self.spec.catalog_id,
            expected_names=self.spec.command_names,
            label=label,
        )
        return RegistrationScopeGeneration(scope, self.spec.generation_family)


@dataclass(slots=True)
class WorkspaceToolPackOwner(_StandardPackOwner):
    """Bind an admitted Workspace pack to revocable Session operations."""

    admission: OwnerContributionAdmissionRecord
    authority_gate: SessionCapabilityOwnerAuthorityGate = field(repr=False)
    options: ToolsOptions = field(default_factory=ToolsOptions, repr=False)
    scope_id: str = ""
    _bound: bool = field(default=False, init=False, repr=False)
    spec: ClassVar[WorkspaceToolPackSpec]
    _requirement: ClassVar[CapabilityRequirement] = replace(
        WORKSPACE_SESSION_COMPOSITION_REQUIREMENT,
        facets=tuple(sorted(WORKSPACE_SESSION_COMPOSITION_REQUIREMENT.facets)),
        optional=False,
    )

    def __post_init__(self) -> None:
        names = self._tool_identities()
        require_reserved_owner_admission(
            self.admission,
            owner_id=self.spec.owner_id,
            plugin_id=self.spec.plugin_id,
            kind="tool_pack",
            contribution_id=self.admission.contribution_id,
            collection_id=self.spec.catalog_id,
            identities=names,
            requirements=(self._requirement,),
            label=self.spec.label,
        )
        if not isinstance(self.options, ToolsOptions):
            raise TypeError(f"{self.spec.label} Tool owner options are invalid")
        self._require_authority()

    def bind(
        self, registration: SessionToolRegistrationPort
    ) -> SessionCapabilityOwnerGenerationBinding:
        label = f"{self.spec.label} Tool"
        _claim_tool_registration(self, registration, label=label)
        return self._bind_scope(partial(self._stage, registration=registration), label=label)

    def _stage(
        self,
        captures: tuple[SessionCapabilityConsumerCapture, ...],
        *,
        registration: SessionToolRegistrationPort,
    ) -> RegistrationScopeGeneration:
        admission, scope_id = self.admission, self.scope_id
        label = f"{self.spec.label} Tool"
        stale_message = f"{self.spec.label} workspace operation generation is stale."
        capture = _require_tool_consumer(
            captures,
            admission,
            self._requirement,
            label=label,
            invalid_capture_type_error=False,
        )
        options, operation_set = workspace_options_from_capture(
            self.options, capture, label=label, stale_message=stale_message
        )
        names = self._tool_identities()
        scope = RegistrationScope(
            product_contribution_registration_owner(admission, scope_id)
        )
        source_info = _ToolPackSourceInfo(
            admission.plugin_id, admission.contribution_id, admission.fingerprint
        )
        try:
            by_name = {item.name: item for item in self._tool_definitions(options)}
            if set(by_name) != set(names):
                raise RuntimeError(f"{label} catalog changed admitted identities")
            for name in names:
                scope.add(
                    registration.stage_runtime_tool(
                        by_name[name], owner=scope.owner, source_info=source_info
                    )
                )
        except BaseException as error:
            operation_set.invalidate(
                f"{self.spec.label} workspace operation generation failed staging."
            )
            rollback_registration_scope(
                scope, error, incomplete_note=f"{label} rollback remains incomplete"
            )
            raise
        return RegistrationScopeGeneration(
            scope,
            self.spec.generation_family,
            invalidate=partial(operation_set.invalidate, stale_message),
        )

    def _tool_identities(self) -> tuple[str, ...]:
        identities = self.spec.tool_packs.get(self.admission.contribution_id)
        if identities is None:
            raise ValueError(f"{self.spec.label} Tool owner admission is not a reserved pack")
        return identities

    def _tool_definitions(self, options: ToolsOptions) -> list[ToolDefinition]:
        return create_builtin_workspace_tool_definitions(self.spec.tool_profile, options=options)


# Keep the original extension points as aliases of the same generation owners.
_StandardCommandPackOwner = StandardCommandPackOwner
_WorkspaceToolPackOwner = WorkspaceToolPackOwner


class ReservedToolPackDisposalError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


_ToolRuntimeT = TypeVar("_ToolRuntimeT")


@dataclass(frozen=True, slots=True, kw_only=True)
class ReservedToolPackSpec:
    """Product declarations checked against a separately admitted Tool pack."""

    owner_id: str
    plugin_id: str
    contribution_id: str
    catalog_id: str
    tool_names: tuple[str, ...]
    requirement: CapabilityRequirement
    label: str
    tool_runtime_facet: str
    disposal_error_type: type[ReservedToolPackDisposalError]
    disposal_error_code: str


@dataclass(slots=True)
class ReservedToolPackOwner(Generic[_ToolRuntimeT]):
    """Validate and bind one reserved Tool pack using its Product's facts."""

    admission: OwnerContributionAdmissionRecord
    authority_gate: SessionCapabilityOwnerAuthorityGate = field(repr=False)
    mode: CapabilityMountMode
    scope_id: str
    _bound: bool = field(default=False, init=False, repr=False)
    spec: ClassVar[ReservedToolPackSpec]

    @classmethod
    def _disposal_error(cls) -> ReservedToolPackDisposalError:
        return cls.spec.disposal_error_type(
            f"{cls.spec.label} generation disposal remains incomplete.",
            code=cls.spec.disposal_error_code,
        )

    def __post_init__(self) -> None:
        require_reserved_owner_admission(
            self.admission,
            owner_id=self.spec.owner_id,
            plugin_id=self.spec.plugin_id,
            kind="tool_pack",
            contribution_id=self.spec.contribution_id,
            collection_id=self.spec.catalog_id,
            identities=self.spec.tool_names,
            requirements=(self.spec.requirement,),
            label=self.spec.label,
        )
        if not isinstance(self.authority_gate, SessionCapabilityOwnerAuthorityGate):
            raise TypeError(f"{self.spec.label} owner requires an authority gate")
        if self.mode not in {"on_demand", "always"}:
            raise ValueError(f"{self.spec.label} owner requires an enabled mount mode")
        require_owner_scope(self.admission, self.scope_id, label=self.spec.label)

    def bind(
        self,
        registration: SessionToolRegistrationPort,
    ) -> SessionCapabilityOwnerGenerationBinding:
        """Claim registration once; the Graph still stages the complete pack."""
        _claim_tool_registration(self, registration, label=self.spec.label)
        return bind_admitted_tool_pack(
            self,
            self.authority_gate,
            registration=registration,
            definitions_from_captures=self._definitions_from_captures,
            generation_family=type(self),
            label=self.spec.label,
            disposal_error=type(self)._disposal_error,
        )

    @classmethod
    def definitions_for_runtime(cls, runtime: _ToolRuntimeT) -> tuple[ToolDefinition, ...]:
        """Build definitions for dormant inspection or a captured runtime."""
        raise NotImplementedError

    @classmethod
    def describe_dormant_tools(cls, runtime: _ToolRuntimeT) -> list[dict[str, object]]:
        """Project the reserved pack using its live definition factory."""
        return [
            project_tool_definition(
                definition, SourceInfo(path=f"<{cls.spec.plugin_id}:{definition.name}>", source="plugin"),
            )
            for definition in cls.definitions_for_runtime(runtime)
        ]

    def definitions_for_capture(self, facets: CapabilityFacetSet) -> tuple[ToolDefinition, ...]:
        runtime = cast(_ToolRuntimeT, facets.require(self.spec.tool_runtime_facet))
        return self.definitions_for_runtime(runtime)

    def _definitions_from_captures(
        self,
        captures: tuple[SessionCapabilityConsumerCapture, ...],
    ) -> tuple[ToolDefinition, ...]:
        capture = _require_tool_consumer(
            captures, self.admission, self.spec.requirement, label=self.spec.label
        )
        definitions = self.definitions_for_capture(capture.facets)
        if tuple(item.name for item in definitions) != self.spec.tool_names:
            raise RuntimeError(f"{self.spec.label} factories changed admitted identities")
        return definitions


# Keep existing internal consumers on the same nominal template.
_ReservedToolPackOwner = ReservedToolPackOwner


_DeferredAssemblyT = TypeVar(
    "_DeferredAssemblyT", bound=_PublishedCapabilityComposition
)
_DeferredAccessT = TypeVar("_DeferredAccessT")
_DeferredCandidateT = TypeVar("_DeferredCandidateT", bound=PreparedDeferredCapability)


async def activate_requested_deferred_tools(
    slot: DeferredCapabilitySlot[_DeferredCandidateT] | None,
    *,
    requested_tools: Iterable[str],
    capability_tools: Iterable[str],
    is_allowed: Callable[[str], bool],
    prepare_session: Callable[[], Awaitable[None]],
    denied: str,
) -> _DeferredCandidateT | None:
    """Admit the requested capability tools before starting the retained slot."""
    requested = set(requested_tools).intersection(capability_tools)
    if slot is None or not requested:
        return None
    if any(not is_allowed(name) for name in requested):
        raise ValueError(denied)
    await prepare_session()
    return await slot.activate(retry=slot.state == "failed")


def include_dormant_tool_infos(
    slot: DeferredCapabilitySlot[_DeferredCandidateT] | None,
    infos: list[dict[str, object]],
    *,
    describe: Callable[[], Iterable[dict[str, object]]],
    is_allowed: Callable[[str], bool],
) -> list[dict[str, object]]:
    """Describe advertised tools during dormancy without creating a generation."""
    if slot is None or slot.active is not None:
        return infos
    known = {item.get("name") for item in infos}
    return [
        *infos,
        *(item for item in describe() if item["name"] not in known and is_allowed(str(item["name"]))),
    ]


class _SessionLanguageServerAccess:
    """Publish a borrowed language-server view while the capability graph owns its lifetime."""

    _lsp_access: CodingLspSessionAccess | None
    _coding_lsp_plugin_capture: CapabilityFacetSet | None
    _capability_graph_runtime: RuntimeCapabilityGraphRuntime
    _deferred_tool_slot: DeferredCapabilitySlot[PreparedDeferredCapability] | None

    _language_server_plugin_id: ClassVar[str]
    _language_server_requirement: ClassVar[CapabilityRequirement]
    _read_language_server_access: ClassVar[staticmethod[[CapabilityFacetSet], CodingLspSessionAccess]]
    _read_profile_capabilities: Callable[[], _PublishedCapabilityComposition | None]

    _language_server_command_name: ClassVar[str]
    _language_server_disabled_message: ClassVar[str]

    def _product_session_commands(self) -> Mapping[
        str, tuple[Callable[[], SessionCommandDescriptor], Callable[[str], Awaitable[object | None]]]
    ]:
        from loushang.harness.session.commands.catalog import (
            language_server_command_descriptor,
        )

        name = self._language_server_command_name
        return {name: (partial(language_server_command_descriptor, name), self.execute_lsp_command)}

    async def execute_lsp_command(self, args: str) -> CommandExecutionResult:
        from loushang.harness.session.command_controller import (
            run_session_language_server_command,
        )

        return await run_session_language_server_command(
            self._language_server_command_access(), args,
            command=self._language_server_command_name,
            disabled_status=disabled_lsp_session_status,
            disabled_message=self._language_server_disabled_message,
        )

    @property
    def _coding_lsp_plugin_assembly(self) -> _PublishedCapabilityComposition | None:
        assembly = self._read_profile_capabilities()
        if assembly is not None and assembly.tool_owner_for(self._language_server_plugin_id) is not None:
            return assembly
        return None

    def _publish_language_server_access(self, assembly: _PublishedCapabilityComposition) -> None:
        if assembly.tool_owner_for(self._language_server_plugin_id) is not None and self._coding_lsp_plugin_capture is None:
            capture = self._capability_graph_runtime.capture(self._language_server_requirement)
            self._lsp_access = self._read_language_server_access(capture)
            self._coding_lsp_plugin_capture = capture

    def _bind_deferred_tool_access(self, generation: PreparedDeferredCapability) -> None:
        self._lsp_access = cast(
            "_DeferredSessionCapabilityGeneration[_PublishedCapabilityComposition, CodingLspSessionAccess]",
            generation,
        ).access

    def get_lsp_status(self) -> LspSessionStatus:
        if self._lsp_access is not None:
            return self._lsp_access.status()
        if self._deferred_tool_slot is not None:
            return LspSessionStatus(enabled=True)
        return disabled_lsp_session_status()

    async def stop_lsp_server(
        self,
        *,
        definition_id: str,
        workspace_root: str,
    ) -> bool:
        if self._lsp_access is None:
            return False
        return await self._lsp_access.stop(
            definition_id=definition_id,
            workspace_root=workspace_root,
        )

    def _language_server_command_access(self) -> CodingLspSessionAccess | None:
        from loushang.harness.workspace.process._lsp_runtime import _DORMANT_LSP_ACCESS

        return self._lsp_access or (
            _DORMANT_LSP_ACCESS if self._deferred_tool_slot is not None else None
        )

    def _clear_deferred_profile_access(self) -> None:
        self._lsp_access = None

    def _clear_retired_profile_access(self) -> None:
        self._coding_lsp_plugin_capture = None
        self._lsp_access = None


@dataclass(slots=True)
class _DeferredSessionCapabilityGeneration(
    Generic[_DeferredAssemblyT, _DeferredAccessT]
):
    """Publish one admitted plugin in a child graph borrowing the Session workspace."""

    _product_id: ClassVar[str]
    _plugin_id: ClassVar[str]
    _label: ClassVar[str]
    _runtime_claim_prefix: ClassVar[str]
    _child_runtime_prefix: ClassVar[str]
    _capability: ClassVar[CapabilityDefinition]
    _tool_requirement: ClassVar[CapabilityRequirement]
    _session_requirement: ClassVar[CapabilityRequirement]
    _tool_owner_type: ClassVar[type[ReservedToolPackOwner]]

    session_id: str
    profile_fingerprint: str
    workspace_binding: CapabilityBundleProviderBinding
    registration: SessionToolRegistrationPort
    assembly_factory: Callable[
        [], Awaitable[tuple[_DeferredAssemblyT, Callable[[], None] | None]]
    ] = field(repr=False)
    current_selection_check: Callable[[], None] | None = field(
        default=None, init=False, repr=False
    )
    assembly: _DeferredAssemblyT | None = field(default=None, init=False, repr=False)
    graph: RuntimeCapabilityGraphRuntime | None = field(
        default=None, init=False, repr=False
    )
    prepared_component: PreparedSessionCapabilityComponent | None = field(
        default=None, init=False, repr=False
    )
    generations: tuple[StagedSessionCapabilityOwnerGeneration, ...] = field(
        default=(), init=False, repr=False
    )
    capture: CapabilityFacetSet | None = field(default=None, init=False, repr=False)
    access: _DeferredAccessT | None = field(default=None, init=False, repr=False)
    receipts: dict[str, tuple[OwnerGenerationRetirementReceipt, ...]] = field(
        default_factory=dict, init=False, repr=False
    )
    _binder: RuntimeCapabilityGraphBinder = field(
        default_factory=RuntimeCapabilityGraphBinder, init=False, repr=False
    )
    _published: bool = field(default=False, init=False, repr=False)
    _closed: bool = field(default=False, init=False, repr=False)
    _component_start: CapabilityComponentAdmissionStart | None = field(
        default=None, init=False, repr=False
    )
    _owner_start: SessionCapabilityOwnerAdmissionStart | None = field(
        default=None, init=False, repr=False
    )

    @classmethod
    def defer(
        cls,
        session: AgentProductSession,
        *,
        session_id: str,
        workspace_binding: CapabilityBundleProviderBinding,
        assemble: Callable[[], tuple[_DeferredAssemblyT, Callable[[], None] | None]],
    ) -> DeferredCapabilitySlot[Self]:
        return DeferredCapabilitySlot(
            DeferredCapabilityDeclaration(
                capability_id=cls._capability.capability_id,
                facet_ids=cls._capability.facets,
                tool_names=cls._tool_owner_type.spec.tool_names,
            ),
            lambda: cls(
                session_id=session_id,
                profile_fingerprint=session._capability_graph_runtime.profile_fingerprint,
                workspace_binding=workspace_binding,
                registration=session._composition.tool_controller,
                assembly_factory=partial(_run_owned_sync, assemble),
            ),
        )

    @classmethod
    def install_selected(
        cls,
        session: AgentProductSession,
        *,
        session_id: str,
        workspace_binding: CapabilityBundleProviderBinding,
        assemble: Callable[[], tuple[_DeferredAssemblyT, Callable[[], None] | None]],
        runtime: PackageProductRuntimeBindingV1 | None,
        management_cleanup: Callable[[], None] | None,
        retain_cleanup: Callable[[Callable[[], None] | None], None],
        install: Callable[[DeferredCapabilitySlot[Self]], None],
    ) -> None:
        """Transfer management cleanup before probing the selected Plugin."""
        retain_cleanup(management_cleanup)
        if runtime is not None:
            selected = runtime.capture_plugin_desired_selection_for(cls._plugin_id)
            if selected.desired_state != "installed_enabled":
                if management_cleanup is not None:
                    management_cleanup()
                    retain_cleanup(None)
                return
        install(cls.defer(
            session,
            session_id=session_id,
            workspace_binding=workspace_binding,
            assemble=assemble,
        ))

    async def prepare(self) -> None:
        if self.assembly is not None or self.graph is not None:
            raise RuntimeError(
                f"deferred {self._label} generation was already prepared"
            )
        assembly, self.current_selection_check = await self.assembly_factory()
        self.assembly = assembly
        self.assert_current()
        if set(assembly.tool_owners) != {self._plugin_id}:
            raise ValueError(
                f"deferred {self._label} generation requires one selected Tool owner"
            )
        owner = assembly.tool_owners.get(self._plugin_id)
        if not isinstance(owner, self._tool_owner_type):
            raise TypeError(f"deferred {self._label} Tool owner is invalid")
        requests = assembly.session_inputs.component_requests
        if len(requests) != 1:
            raise ValueError(f"deferred {self._label} requires one Component request")
        request = requests[0]
        if not isinstance(request, SessionCapabilityComponentRequest):
            raise ValueError(f"deferred {self._label} requires one Component request")
        if request.capability_id != self._capability.capability_id:
            raise ValueError(f"deferred Component request is not {self._label}")
        admissions = tuple(
            item
            for item in assembly.session_inputs.product_composition.catalog_admissions
            if item.plugin_id == self._plugin_id
        )
        if len(admissions) != 1:
            raise ValueError(f"deferred {self._label} requires one Tool admission")
        [admission] = admissions
        if self.workspace_binding.visibility_gates:
            raise ValueError(
                f"deferred {self._label} requires an ungated workspace binding"
            )
        await _run_owned_sync(
            assembly.claim_runtime,
            f"{self._runtime_claim_prefix}:{self.session_id}",
        )
        component_host = assembly.component_host
        self._component_start = request.begin_admission(component_host)
        binding = owner.bind(self.registration)
        self._owner_start = binding.authority_gate.begin(admission)
        self.prepared_component = await _run_owned_sync(
            request.prepare_component, component_host, self._component_start
        )
        graph = RuntimeCapabilityGraphRuntime(
            product_id=self._product_id,
            runtime_id=f"{self._child_runtime_prefix}:{self.session_id}",
            profile_fingerprint=self.profile_fingerprint,
        )
        self.graph = graph
        plan = RuntimeCapabilityGraphPlanner().plan(
            CapabilityGraphPlanRequest(
                product_id=self._product_id,
                roots=(self._capability.capability_id,),
                definitions=(
                    WORKSPACE_CAPABILITY_DEFINITION,
                    self._capability,
                ),
                providers=(
                    self.workspace_binding.provider,
                    request.resolved.provider,
                ),
            )
        )
        await self._binder.bind(
            graph,
            plan,
            (
                replace(self.workspace_binding, dispose=None),
                self.prepared_component.binding,
            ),
        )
        self.prepared_component.commit_after_graph_publication()
        entries = tuple(
            item
            for item in assembly.session_inputs.product_composition.consumer_requirements.satisfied_entries
            if item.admission_fingerprint == admission.fingerprint
        )
        if len(entries) != 1 or entries[0].requirement != self._tool_requirement:
            raise ValueError(f"deferred {self._label} Tool Consumer entry changed")
        capture = SessionCapabilityConsumerCapture(
            entry=entries[0],
            facets=graph.capture(self._tool_requirement),
        )
        try:
            self.generations = await stage_session_capability_owner_generations(
                admissions=(admission,),
                bindings=(binding,),
                captures=(capture,),
                started_admissions=(self._owner_start,),
            )
        except SessionCapabilityOwnerGenerationStagingError as error:
            self.generations = error.pending_generations
            raise
        self.capture = graph.capture(self._session_requirement)
        self.access = self._access_from(self.capture)
        self.receipts = {
            plugin_id: tuple(
                capture_owner_generation_receipts(
                    self.generations, plugin_id, prepared=True
                )
            )
            for plugin_id in assembly.management_leases
        }
        await _run_owned_sync(assembly.prepare_owner_generations, self.receipts)

    def _access_from(self, capture: CapabilityFacetSet) -> _DeferredAccessT:
        raise NotImplementedError

    def publish(self) -> None:
        if self.assembly is None or self.access is None or not self.generations:
            raise RuntimeError(f"deferred {self._label} generation is not prepared")
        if self._published:
            return
        self.assert_current()
        commit_session_capability_owner_generations(self.generations)
        self.assembly.publish_owner_generations(self.receipts)
        self._published = True
        self.assembly.close()
        self._release_starts()

    def assert_current(self) -> None:
        check = self.current_selection_check
        if check is not None:
            check()

    async def dispose(self) -> None:
        if self._closed:
            return
        self._release_starts()
        if self.generations:
            await dispose_session_capability_owner_generations(self.generations)
            self.generations = ()
        graph = self.graph
        if graph is not None:
            codes = await self._binder.dispose(graph)
            if codes or graph.has_pending_retirements:
                raise RuntimeError(
                    f"deferred {self._label} graph retirement remains incomplete: "
                    + ", ".join(codes)
                )
        component = self.prepared_component
        if component is not None:
            await component.abort_uncommitted()
            self.prepared_component = None
        assembly = self.assembly
        if assembly is not None:
            assembly.close()
            if self.receipts:
                assembly.retire_owner_generations(self.receipts)
                self.receipts = {}
            assembly.confirm_runtime_retirement(
                graph_closed=graph is None or graph.is_closed,
                runtime_was_published=graph is not None and graph.snapshot is not None,
                graph_has_pending_retirements=(
                    graph.has_pending_retirements if graph is not None else False
                ),
                owner_generations_remaining=bool(self.generations),
                component_generations_remaining=False,
            )
            assembly.release_management()
            assembly.cleanup_private_state()
        self.capture = None
        self.access = None
        self._closed = True

    def _release_starts(self) -> None:
        component_start = self._component_start
        if component_start is not None:
            component_start.host.abort_admission_start(component_start)
            self._component_start = None
        owner_start = self._owner_start
        if owner_start is not None:
            owner_start.authority_gate.abort(owner_start)
            self._owner_start = None
