"""Canonical Product transcript coordination in the existing AppHost integration.

The actual Product adapter remains the sole catalog instance. Transcript readers,
factory/writer and StoreAdmission remain the original resource owners. Product
hooks project values or name actual constructors; none reborrow Code IO programs.
"""

from __future__ import annotations

import asyncio
import errno
import os
import sys
import threading
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Generic,
    Protocol,
    Self,
    TypedDict,
    TypeVar,
    cast,
)

from loushang.apphost._ownership import _ClaimedCandidateView, _OpenedCandidateView
from loushang.apphost.contracts import (
    ClaimedSessionCandidateV1,
    OpenedProductCandidateV1,
    SessionBindingKeyV1,
    SessionCandidateLeaseV1,
    SessionCandidateMode,
    SessionCandidateRefV1,
    SessionCreateIntentV1,
    SessionCreateRequestV1,
    SessionDiscoveryScope,
    SessionIdentityCatalogPortV1,
    SessionIdentityEnvelopeV1,
    SessionIdentityProjectionV1,
    _session_binding_key,
)
from loushang.apphost.workspace_registry import (
    Workspace,
    WorkspaceFileRead,
    WorkspacePath,
    WorkspacePreviewError,
    WorkspaceRegistrationError,
    capture_workspace_runtime_paths,
)
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    SessionAvailabilityV1,
    SessionCompatibilityV1,
    SessionDiscoveryCandidateV1,
    SessionIdentityV1,
    SessionOpenSpecV1,
    SessionScopeV1,
    WorkspaceInfoV1,
    WorkspaceRequestV1,
    WorkspaceResultV1,
)
from loushang.appserver.protocol.workspace_preview import (
    WorkspaceDirectoryPreviewV1,
    WorkspaceFilePreviewV1,
    WorkspacePreviewEntryV1,
    WorkspacePreviewRequestV1,
    WorkspacePreviewV1,
)
from loushang.appservice.discovery_ports import (
    HostedSessionDiscoveryScopeV1,
    HostedSessionDiscoverySnapshotV1,
)
from loushang.appservice.managed_mux import TEMPORARY_MUX, project_mux_name
from loushang.foundation.json import JSONValue
from loushang.harness.conversation import ConversationHeader
from loushang.harness.journal._owned_io import settled_io
from loushang.harness.package_product.product_runtime import guard_unbound_factory
from loushang.harness.session._cleanup import get_session_construction_cleanup
from loushang.harness.session.inspection import inspect_session_changes
from loushang.harness.transcript import (
    AgentTranscriptLifecycleContext,
    AgentTranscriptLifecycleSession,
    AgentTranscriptSessionFactory,
    _canonical_header,
)
from loushang.harness.transcript._canonical_header import (
    _CanonicalTranscriptSourceMethods,
    read_canonical_transcript_header,
    transcript_fingerprint_revision,
)
from loushang.harness.transcript.jsonl_file import AgentTranscriptFileLayout
from loushang.harness.transcript.product_session import ProductTranscriptSession
from loushang.harness.transcript.session_catalog import SessionDiscoveryReadBudget
from loushang.harness.transcript.store_admission import (
    TranscriptStoreAdmission,
    _TranscriptStoreCatalogObservations,
)
from loushang.harness.workspace.hosted import HostedWorkspace
from loushang.harness.workspace.inspection import inspect_workspace

if TYPE_CHECKING:
    from loushang.agent.types import StreamFn
    from loushang.ai.model import Model, ModelSelection
    from loushang.apphost.integrations.resource_access import HostedResourceAccess
    from loushang.apphost.integrations.session_control import SessionModelsV1
    from loushang.apphost.workspace_registry import HostWorkspaceRegistryPort
    from loushang.foundation.reasoning import ThinkingLevel
    from loushang.harness.approval import InteractiveApprovalResolver
    from loushang.harness.capabilities.tools import ToolSelection
    from loushang.harness.config.agent import SettingsManager
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeFactoryPort,
    )
    from loushang.harness.policy import PolicyEvaluator
    from loushang.harness.session.agent_product import AgentProductSession
    from loushang.harness.session.bootstrap_services import BootstrapServices
    from loushang.harness.session.bootstrap_utils import NoToolsMode
    from loushang.harness.tools.core import ToolDefinition
    from loushang.harness.transcript._resume_continuation import (
        _ResumeWriterHistory,
        _SourcedResumeHistory,
    )
    from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory


_WORKSPACE_CREATE_ERRORS: dict[int | None, AppErrorCodeV1] = {
    errno.ENOENT: AppErrorCodeV1.NOT_FOUND,
    errno.EEXIST: AppErrorCodeV1.ALREADY_EXISTS,
    errno.ENOTDIR: AppErrorCodeV1.INVALID_REQUEST,
    errno.ELOOP: AppErrorCodeV1.INVALID_REQUEST,
    errno.EINVAL: AppErrorCodeV1.INVALID_REQUEST,
    errno.ENAMETOOLONG: AppErrorCodeV1.INVALID_REQUEST,
    errno.EACCES: AppErrorCodeV1.PERMISSION_DENIED,
    errno.EPERM: AppErrorCodeV1.PERMISSION_DENIED,
    errno.EROFS: AppErrorCodeV1.PERMISSION_DENIED,
}


class CanonicalTranscriptScope(Protocol):
    @property
    def scope(self) -> SessionScopeV1: ...
    @property
    def session_dir(self) -> Path: ...
    @property
    def cwd(self) -> Path: ...
    @property
    def discovery_scope(self) -> SessionDiscoveryScope: ...
    @property
    def fingerprint(self) -> str: ...
    @property
    def source_id(self) -> str: ...
    @property
    def workspace_id(self) -> str | None: ...
    @property
    def historical_origin(self) -> bool: ...


def session_identity_matches_open(
    request: SessionOpenSpecV1, identity: SessionIdentityV1
) -> bool:
    return (
        identity.product_id == request.product_id
        and identity.continuity_id == request.continuity_id
        and identity.scope is request.scope
        and identity.scope_fingerprint == request.scope_fingerprint
        and (request.session_id is None or identity.session_id == request.session_id)
    )


class CanonicalTranscriptRecord(Protocol):
    @property
    def projection(self) -> SessionIdentityProjectionV1: ...
    @property
    def identity(self) -> SessionIdentityV1: ...
    @property
    def scope(self) -> CanonicalTranscriptScope: ...
    @property
    def path(self) -> Path: ...
    @property
    def operation_id(self) -> str: ...
    @property
    def header(self) -> ConversationHeader: ...
    @property
    def compatible(self) -> bool: ...


def canonical_discovery_scope(scope: SessionScopeV1) -> SessionDiscoveryScope:
    return (
        SessionDiscoveryScope.CURRENT_DIRECTORY
        if scope is SessionScopeV1.CWD
        else SessionDiscoveryScope.USER_GLOBAL_CANONICAL
    )


def validate_canonical_transcript_scope(
    scope: SessionScopeV1, session_dir: Path, cwd: Path, *, historical_origin: bool,
) -> None:
    if type(scope) is not SessionScopeV1:
        raise ValueError("invalid hosted scope")
    for path in (session_dir, cwd):
        if not isinstance(path, Path) or not path.is_absolute():
            raise ValueError("hosted scope requires admitted absolute paths")
        if (path != cwd or not historical_origin) and path != path.resolve():
            raise ValueError("hosted scope paths must already be canonical")
    if not historical_origin and not cwd.is_dir():
        raise ValueError("hosted workspace must exist")


def canonical_transcript_scope_fingerprint(
    scope: SessionScopeV1, root: Path, cwd: str, *, namespace: str,
) -> str:
    parts = [namespace, scope.value, os.path.normcase(str(root))]
    if scope is SessionScopeV1.CWD:
        parts.append(os.path.normcase(cwd))
    return sha256("\0".join(parts).encode()).hexdigest()


def _registered_workspace_fingerprint(
    scope: SessionScopeV1, workspace_id: str, *, namespace: str,
) -> str:
    document = f"{namespace}\0{scope.value}\0{workspace_id}"
    return sha256(document.encode()).hexdigest()


def canonical_hosted_scope_fingerprint(
    scope: CanonicalTranscriptScope, *,
    path_fingerprint: Callable[[SessionScopeV1, Path, str], str],
    workspace_namespace: str,
) -> str:
    """Identify a registered workspace view or its original path-bound scope."""
    if scope.workspace_id is not None:
        return _registered_workspace_fingerprint(
            scope.scope, scope.workspace_id, namespace=workspace_namespace,
        )
    return path_fingerprint(scope.scope, scope.session_dir, str(scope.cwd))


def canonical_session_identity_from_envelope(
    envelope: SessionIdentityEnvelopeV1,
    *,
    discovery_scope: SessionDiscoveryScope,
    scope_fingerprint: str,
    product_id: str,
    label: str,
) -> SessionIdentityV1:
    """Project a path-free AppHost envelope at the Product service boundary."""
    if type(envelope) is not SessionIdentityEnvelopeV1 or envelope.product_id != product_id:
        raise ValueError(f"{label} hosted Session envelope is invalid")
    if type(discovery_scope) is not SessionDiscoveryScope:
        raise TypeError(f"{label} hosted discovery scope is invalid")
    scope = (
        SessionScopeV1.CWD
        if discovery_scope is SessionDiscoveryScope.CURRENT_DIRECTORY
        else SessionScopeV1.USER_HOME
    )
    return SessionIdentityV1(
        product_id=envelope.product_id,
        continuity_id=envelope.continuity_id,
        session_id=envelope.session_id,
        scope=scope,
        scope_fingerprint=scope_fingerprint,
    )


def canonical_create_session_id(request: SessionCreateRequestV1, *, namespace: str) -> str:
    parts = (namespace, request.product_id, request.creator_scope_id, request.operation_id)
    return sha256("\0".join(parts).encode()).hexdigest()


def project_canonical_transcript_identity(
    scope: CanonicalTranscriptScope, identity: SessionIdentityV1, revision: str, *,
    product_id: str, compatibility_id: str, format_id: str,
) -> SessionIdentityProjectionV1:
    envelope = SessionIdentityEnvelopeV1(
        product_id, compatibility_id, identity.continuity_id, identity.session_id,
        format_id, identity.session_id,
    )
    return SessionIdentityProjectionV1(
        SessionCandidateRefV1(scope.source_id, identity.session_id, revision),
        scope.discovery_scope, SessionCandidateMode.CANONICAL, envelope,
    )


def canonical_create_metadata(
    intent: SessionCreateIntentV1,
    scope: CanonicalTranscriptScope,
    session_id: str,
    *,
    compatibility_id: str,
) -> dict[str, JSONValue]:
    return {
        "version": 1,
        "compatibilityId": compatibility_id,
        "continuityId": intent.request.requested_continuity_id,
        "sessionId": session_id,
        "scope": scope.scope.value,
        "scopeFingerprint": scope.fingerprint,
        "operationId": intent.request.operation_id,
    }


def read_canonical_create_identity(
    header: ConversationHeader,
    *,
    scope: SessionScopeV1,
    fingerprint: str,
    product_id: str,
    metadata_key: str,
    create_identity: Callable[[SessionCreateRequestV1], str],
    error: type[RuntimeError],
) -> tuple[SessionIdentityV1, str, str]:
    """Authenticate versioned create metadata against its original catalog scope."""
    raw = header.metadata.get(metadata_key)
    if not isinstance(raw, Mapping) or set(raw) != {
        "version",
        "compatibilityId",
        "continuityId",
        "sessionId",
        "scope",
        "scopeFingerprint",
        "operationId",
    }:
        raise error()
    if type(raw["version"]) is not int or raw["version"] != 1:
        raise error()
    if any(type(value) is not str for key, value in raw.items() if key != "version"):
        raise error()
    if (
        raw["sessionId"] != header.conversation_id
        or raw["scope"] != scope.value
        or raw["scopeFingerprint"] != fingerprint
    ):
        raise error()
    operation_id = cast(str, raw["operationId"])
    continuity_id = cast(str, raw["continuityId"])
    request = SessionCreateRequestV1(
        product_id,
        fingerprint,
        operation_id,
        requested_continuity_id=continuity_id,
        requested_scope=canonical_discovery_scope(scope),
    )
    if create_identity(request) != header.conversation_id:
        raise error()
    identity = SessionIdentityV1(
        product_id, continuity_id, header.conversation_id, scope, fingerprint
    )
    return identity, cast(str, raw["compatibilityId"]), operation_id


@dataclass(frozen=True, slots=True)
class _CanonicalHostedIdentityPolicy:
    product_id: str
    compatibility_id: str
    metadata_key: str
    create_namespace: str
    workspace_namespace: str
    filename_prefix: str
    format_id: str

    def create_identity(self, request: SessionCreateRequestV1) -> str:
        return canonical_create_session_id(request, namespace=self.create_namespace)

    def filename(self, session_id: str) -> str:
        return f"{self.filename_prefix}{session_id}.jsonl"

    def session_path(
        self, root: Path, session_id: str, *, error: type[RuntimeError],
    ) -> Path:
        if len(session_id) != 64 or any(char not in "0123456789abcdef" for char in session_id):
            raise error()
        return root / self.filename(session_id)

    def header_identity(
        self, header: ConversationHeader, *, scope: SessionScopeV1,
        fingerprint: str, error: type[RuntimeError],
    ) -> tuple[SessionIdentityV1, str, str]:
        return read_canonical_create_identity(
            header, scope=scope, fingerprint=fingerprint,
            product_id=self.product_id, metadata_key=self.metadata_key,
            create_identity=self.create_identity, error=error,
        )

    def header_metadata(
        self, intent: SessionCreateIntentV1, scope: CanonicalTranscriptScope, session_id: str,
    ) -> dict[str, JSONValue]:
        return {self.metadata_key: canonical_create_metadata(
            intent, scope, session_id, compatibility_id=self.compatibility_id,
        )}


@asynccontextmanager
async def close_unpublished_candidate(
    close: Callable[[], Awaitable[None]],
) -> AsyncIterator[None]:
    """On failed construction, settle the candidate that still holds custody."""
    try:
        yield
    except BaseException:
        await close()
        raise


class _AsyncBinding(Protocol):
    async def close(self) -> None: ...


RecordT = TypeVar("RecordT", bound=CanonicalTranscriptRecord)
CandidateT = TypeVar("CandidateT")
BindingInputT = TypeVar("BindingInputT")
ProductBindingT = TypeVar("ProductBindingT")
BindingT = TypeVar("BindingT", bound=_AsyncBinding)
HistoryT = TypeVar("HistoryT", bound="_SourcedResumeHistory")
HeaderProjectionT = TypeVar("HeaderProjectionT")
ManagerT = TypeVar("ManagerT", bound=ProductTranscriptSession)
DisplayT = TypeVar("DisplayT", bound=_AsyncBinding)
ResumeSourceT = TypeVar("ResumeSourceT")
_HistoryQueryT = TypeVar("_HistoryQueryT")
_HistoryOutcomeT = TypeVar("_HistoryOutcomeT")


class _BackgroundResumeBinding(_AsyncBinding, Protocol):
    async def start_background_planning(self) -> None: ...


_BackgroundResumeBindingT = TypeVar("_BackgroundResumeBindingT", bound=_BackgroundResumeBinding)


class _CanonicalHistoryCandidateBinding(
    _CanonicalTranscriptSourceMethods,
    Generic[RecordT, BindingT, ManagerT, BindingInputT, ProductBindingT, DisplayT, ResumeSourceT],
):
    """Hold the detached display and its original Writer until transfer or close."""

    _transcript_byte_budget: ClassVar[int]
    _candidate_error: ClassVar[type[RuntimeError]]
    _display_type: Callable[[], type[DisplayT]]
    _resume_source: Callable[..., ResumeSourceT]

    def __init__(
        self,
        record: RecordT,
        binding: BindingT,
        require_accepting: Callable[[], None],
        *,
        manager_type: type[ManagerT],
        writer_factory: AgentTranscriptSessionFactory[BindingInputT, ProductBindingT],
    ) -> None:
        self.record = record
        self._binding: BindingT | None = binding
        self._require_accepting = require_accepting
        self._manager_type = manager_type
        self._writer_factory = writer_factory

    @property
    def supports_writable_resume(self) -> bool:
        return self._writer_factory.owns_persistent_sessions

    def _maximum_transcript_bytes(self) -> int:
        return self._transcript_byte_budget

    def _catalog_error_class(self) -> type[RuntimeError]:
        return self._candidate_error

    def require_current_source(self) -> None:
        self._require_accepting()
        self._require_source_revision(
            self.record.path, self.record.projection.reference.revision
        )

    def _require_display(self) -> DisplayT:
        self.require_current_source()
        binding = self._binding
        if type(binding) is not self._display_type():
            raise self._catalog_error()
        return cast(DisplayT, binding)

    def take_binding(self) -> DisplayT:
        binding = self._require_display()
        self._binding = None
        return binding

    def take_resume_source(self) -> ResumeSourceT:
        """Transfer the exact display with the Writer selected at open."""
        source = self._resume_source(
            record=self.record,
            history_binding=self._require_display(),
            manager_type=self._manager_type,
            writer_factory=self._writer_factory,
            _require_accepting=self._require_accepting,
        )
        self._binding = None
        return source

    async def close(self) -> None:
        binding = self._binding
        if binding is not None:
            await binding.close()
            self._binding = None


class _CanonicalResumeSource(Generic[RecordT, BindingT, HistoryT]):
    """Retain the detached view across a verified update by its original Writer."""

    __slots__ = ()

    record: RecordT
    history_binding: BindingT
    _require_accepting: Callable[[], None]
    _closed: bool
    _candidate_error: ClassVar[type[RuntimeError]]
    _history_type: type[HistoryT]
    _history_read_limit: ClassVar[int]
    _history_snapshot_reader: Callable[..., HistoryT]

    def _history_display_factory(self) -> Callable[[SessionIdentityV1, HistoryT], BindingT]:
        raise NotImplementedError

    async def construct_hosted_resume(
        self, build: Callable[[Self], _BackgroundResumeBindingT],
    ) -> _BackgroundResumeBindingT:
        return await self._construct_hosted_resume(
            build, require_accepting=self._require_accepting,
        )

    async def _construct_hosted_resume(
        self, build: Callable[[Self], _BackgroundResumeBindingT], *,
        require_accepting: Callable[[], None],
    ) -> _BackgroundResumeBindingT:
        """Hold the transferred display and Writer source until planning starts."""
        async with close_unpublished_candidate(self.close):
            binding = build(self)
        async with close_unpublished_candidate(binding.close):
            await binding.start_background_planning()
            require_accepting()
            return binding

    def _source_revision(self, path: Path) -> str:
        return _canonical_header.canonical_transcript_revision(
            path, maximum_bytes=lambda: self._history_read_limit, error=self._candidate_error,
        )

    @property
    def history(self) -> HistoryT:
        return self._read_display_history()

    def _read_display_history(self) -> HistoryT:
        if self._closed:
            raise self._candidate_error()
        history = getattr(self.history_binding, "resume_history", None)
        if type(history) is not self._history_type:
            raise self._candidate_error()
        return cast(HistoryT, history)

    def require_current_source(self) -> None:
        if self._closed:
            raise self._candidate_error()
        self._require_accepting()
        if self._source_revision(self.record.path) != transcript_fingerprint_revision(
            self.history.source_fingerprint
        ):
            raise self._candidate_error()

    async def refresh_after_model_change(
        self,
        manager: ProductTranscriptSession,
    ) -> None:
        """Refresh the detached view from the original Writer before releasing it."""
        from loushang.harness.transcript._resume_continuation import (
            read_history_after_writer_update,
        )

        bind = self._history_display_factory()
        previous = self.history_binding
        history = await read_history_after_writer_update(
            self.record.path,
            manager,
            read=partial(self._history_snapshot_reader, max_bytes=self._history_read_limit),
            current_header=lambda: self.record.header,
            error=self._candidate_error,
        )
        # Storage belongs to the concrete slotted Product record.
        self.history_binding = bind(self.record.identity, history)  # type: ignore[misc]
        await previous.close()

    async def close(self) -> None:
        if not self._closed:
            self._closed = True  # type: ignore[misc]
            await self.history_binding.close()


class _HostedWritableSessionOptions(TypedDict):
    active_tool_names: list[str] | None
    stream_fn: StreamFn | None
    system_prompt: str | None
    output_capture_factory: ExecCaptureFactory | None


class _HostedWritableSessionInputs(_HostedWritableSessionOptions, Generic[ManagerT]):
    session_manager: ManagerT
    services: BootstrapServices
    approval_resolver: InteractiveApprovalResolver
    tools: list[ToolDefinition] | None
    no_tools: NoToolsMode | None
    allowed_tool_names: list[str] | ToolSelection
    model: Model | ModelSelection | None
    use_default_model: bool
    tool_policy_evaluator: PolicyEvaluator | None
    package_product_runtime_factory: PackageProductRuntimeFactoryPort | None


_HostedFactoryManagerT = TypeVar("_HostedFactoryManagerT", contravariant=True)


_HostedWritableSessionT = TypeVar("_HostedWritableSessionT", bound="AgentProductSession")


class _ConstructHostedRuntimeSession(Protocol[_HostedFactoryManagerT, _HostedWritableSessionT]):
    def __call__(
        self,
        manager: _HostedFactoryManagerT,
        acquire_factory: Callable[[], PackageProductRuntimeFactoryPort | None],
        build: Callable[[PackageProductRuntimeFactoryPort | None], _HostedWritableSessionT],
        /,
        *,
        supplied_factory: PackageProductRuntimeFactoryPort | None,
    ) -> _HostedWritableSessionT: ...


_HostedPublicationT = TypeVar("_HostedPublicationT")


_HostedWritableSessionContra = TypeVar(
    "_HostedWritableSessionContra", bound="AgentProductSession", contravariant=True,
)
_HostedPublicationCo = TypeVar("_HostedPublicationCo", covariant=True)


class _ProjectHostedWritable(Protocol[_HostedWritableSessionContra, _HostedPublicationCo]):
    def __call__(
        self, session: _HostedWritableSessionContra, identity: SessionIdentityV1,
        approval: InteractiveApprovalResolver, /, *,
        workspace: Path, resource_access: HostedResourceAccess, user_choice_enabled: bool,
    ) -> _HostedPublicationCo: ...


class _CanonicalWritableCandidateBinding(Generic[RecordT, ManagerT]):
    """Retain the original Writer or its completed Session until it transfers."""

    _candidate_error: ClassVar[type[RuntimeError]]

    def __init__(
        self, record: RecordT, manager: ManagerT, *, created: bool = False
    ) -> None:
        self.record = record
        self.created = created
        self._manager: ManagerT | None = manager
        self._dispose: Callable[[], Awaitable[None]] | None = (
            manager.dispose_runtime_profile
        )

    def manager_for_construction(self) -> ManagerT:
        if self._manager is None:
            raise self._candidate_error()
        return self._manager

    @asynccontextmanager
    async def construct_with_writer(self) -> AsyncIterator[ManagerT]:
        """Transfer a completed candidate and retain failed construction for retry."""
        manager = self.manager_for_construction()
        try:
            yield manager
            self.take_manager()
        except BaseException as error:
            cleanup = get_session_construction_cleanup(error)
            if cleanup is not None and getattr(cleanup.candidate, "session_manager", None) is manager:
                self._dispose = cleanup.retry_cleanup
            await self.close()
            raise

    async def construct_hosted_session(
        self,
        *,
        workspace: _HostedWorkspaceOpening[_HostedWorkspaceT],
        tools: list[ToolDefinition] | None,
        allowed: list[str] | None,
        model: Model | ModelSelection | None,
        open_services: Callable[[], BootstrapServices],
        runtime_factory: Callable[[ManagerT], PackageProductRuntimeFactoryPort] | None,
        runtime_selection: _HostedRuntimeSelection[ManagerT],
        acquire_runtime_factory: Callable[[ManagerT, BootstrapServices], PackageProductRuntimeFactoryPort | None],
        construct_ordinary: _ConstructHostedRuntimeSession[ManagerT, _HostedWritableSessionT],
        options: _HostedWritableSessionOptions,
        build: Callable[[_HostedWritableSessionInputs[ManagerT]], _HostedWritableSessionT],
        project: _ProjectHostedWritable[_HostedWritableSessionT, _HostedPublicationT],
    ) -> _HostedPublicationT:
        """Keep the Writer through configuration, construction and publication."""
        from loushang.harness.approval import (
            DenyApprovalResolver,
            InteractiveApprovalResolver,
        )
        from loushang.harness.tools.workspace import workspace_tool_runtime_settings

        from .resource_tools import bind_hosted_session_tools

        identity = self.record.identity
        async with self.construct_with_writer() as manager:
            approval = InteractiveApprovalResolver(fallback=DenyApprovalResolver())
            resources = workspace.bind_resources(manager, identity=identity)
            selected_tools, no_tools, allowed_names = bind_hosted_session_tools(
                resources, tools, workspace=workspace.attached,
                resource_tools=workspace.resource_tools, allowed=allowed,
            )
            services = open_services()
            policy = workspace_tool_runtime_settings(services.settings_manager).policy_engine
            if runtime_factory is None:
                selected_factory = runtime_selection.factory_for_session(
                    manager, settings_manager=services.settings_manager,
                )
            else:
                selected_factory = runtime_factory(manager)
                if selected_factory is None:
                    raise TypeError("Package Product runtime factory is required")
            created, selected_model, tool_policy = self.prepare_opening_environment(
                model, lambda selection: services.model_registry.build_model(selection),
                policy, workspace.policy,
                runtime_factory=selected_factory,
            )
            session = construct_ordinary(
                manager,
                lambda: acquire_runtime_factory(manager, services),
                lambda runtime: build(_HostedWritableSessionInputs(
                    session_manager=manager, services=services, approval_resolver=approval,
                    tools=selected_tools, no_tools=no_tools, allowed_tool_names=allowed_names,
                    model=selected_model, use_default_model=created,
                    tool_policy_evaluator=tool_policy, package_product_runtime_factory=runtime,
                    **options,
                )),
                supplied_factory=selected_factory,
            )
            await self.prepare_session_publication(session, created=created)
            return project(
                session, identity, approval, workspace=workspace.cwd,
                resource_access=resources, user_choice_enabled=workspace.user_choice_enabled,
            )

    def resolve_opening_model(
        self, model: Model | ModelSelection | None, *, created: bool,
        build_model: Callable[[ModelSelection], Model],
    ) -> Model | ModelSelection | None:
        if created or model is None:
            return model
        from loushang.harness.session.model_resolution import (
            resolve_recorded_session_model,
        )

        manager = self.manager_for_construction()
        return resolve_recorded_session_model(
            manager.build_session_context().model, model, build_model=build_model,
        )

    def prepare_opening_environment(
        self,
        model: Model | ModelSelection | None,
        build_model: Callable[[ModelSelection], Model],
        policy: PolicyEvaluator | None,
        workspace_policy: PolicyEvaluator | None,
        *,
        runtime_factory: PackageProductRuntimeFactoryPort | None,
    ) -> tuple[bool, Model | ModelSelection | None, PolicyEvaluator | None]:
        """Resolve the opening configuration while the current factory is protected."""
        from .resource_tools import HostReferencePolicy

        with guard_unbound_factory(runtime_factory):
            created = self.created
            selected_model = self.resolve_opening_model(model, created=created, build_model=build_model)
            tool_policy = (
                HostReferencePolicy.bind_workspace(policy, workspace_policy)
                if workspace_policy is not None or policy else None
            )
            return created, selected_model, tool_policy

    async def prepare_session_publication(self, session: AgentProductSession, *, created: bool) -> None:
        """Retain the Session for cleanup and record its initial route before transfer."""
        manager = self.manager_for_construction()
        self._dispose = session.dispose
        agent = session.agent

        from loushang.ai.model import normalize_model_selection
        from loushang.ai.model.selection import is_usable_model_selection

        selection = normalize_model_selection(agent.model)
        if created and selection is not None and is_usable_model_selection(selection):
            await manager.append_model_change(
                selection.provider, selection.model_id, endpoint_id=selection.endpoint_id,
            )
            if agent.thinking_level is not None:
                await manager.append_thinking_level_change(agent.thinking_level)

    def take_manager(self) -> ManagerT:
        if self._manager is None:
            raise self._candidate_error()
        manager, self._manager = self._manager, None
        self._dispose = None
        return manager

    async def close(self) -> None:
        if self._dispose is not None:
            await self._dispose()
            self._dispose = None
            self._manager = None


class _CanonicalClaimedCandidate(_ClaimedCandidateView[BindingT]):
    async def close(self) -> None:
        await self.opaque_binding.close()


class _CanonicalRecordBinding(Protocol):
    @property
    def record(self) -> CanonicalTranscriptRecord: ...


RecordBindingT = TypeVar("RecordBindingT", bound=_CanonicalRecordBinding)


def require_hosted_construction_candidate(
    candidate: object,
    binding_key: SessionBindingKeyV1,
    *,
    binding_types: tuple[type[RecordBindingT], ...],
    error: type[RuntimeError],
) -> RecordBindingT:
    """Check the borrowed canonical binding before workspace or Writer access."""
    if type(candidate) not in binding_types:
        raise error()
    binding = cast(RecordBindingT, candidate)
    if binding_key != _session_binding_key(binding.record.identity):
        raise error()
    return binding


_HostedWorkspaceT = TypeVar("_HostedWorkspaceT", bound=HostedWorkspace)
_HostedScopeT = TypeVar("_HostedScopeT", bound=CanonicalTranscriptScope)


@dataclass(frozen=True, slots=True)
class _HostedWorkspaceOpening(Generic[_HostedWorkspaceT]):
    attached: _HostedWorkspaceT | None
    cwd: Path
    settings_cwd: Path | None
    resource_tools: bool
    user_choice_enabled: bool
    policy: PolicyEvaluator | None

    def bind_resources(
        self, manager: ManagerT, *, identity: SessionIdentityV1,
    ) -> HostedResourceAccess:
        from .resource_access import HostedResourceAccess

        manager._bind_hosted_workspace(self.attached)
        return HostedResourceAccess(
            identity.session_id, manager.session_dir, lambda: manager.entries, self.attached,
        )


class _HostedResumeConstructionSource(Protocol):
    async def _construct_hosted_resume(
        self, build: Callable[[Self], _BackgroundResumeBindingT], *,
        require_accepting: Callable[[], None],
    ) -> _BackgroundResumeBindingT: ...


_ResumeConstructionSourceT = TypeVar("_ResumeConstructionSourceT", bound=_HostedResumeConstructionSource)
_ResumeConstructionSourceCo = TypeVar(
    "_ResumeConstructionSourceCo", bound=_HostedResumeConstructionSource, covariant=True,
)
_HistoryDisplayCo = TypeVar("_HistoryDisplayCo", bound=_AsyncBinding, covariant=True)


class _HostedHistoryCandidate(
    _CanonicalRecordBinding, Protocol[_HistoryDisplayCo, _ResumeConstructionSourceCo],
):
    @property
    def supports_writable_resume(self) -> bool: ...

    def take_binding(self) -> _HistoryDisplayCo: ...

    def take_resume_source(self) -> _ResumeConstructionSourceCo: ...


class _HostedRuntimeSelection(Protocol[_HostedFactoryManagerT]):
    def close(self) -> None: ...

    def factory_for_session(
        self, manager: _HostedFactoryManagerT, /, *, settings_manager: SettingsManager,
    ) -> PackageProductRuntimeFactoryPort | None: ...


class HostedCandidateConstruction(
    Generic[
        _HostedScopeT, _HostedWorkspaceT, ManagerT, RecordT, DisplayT,
        _ResumeConstructionSourceT, _BackgroundResumeBindingT, _HostedWritableSessionT, _HostedPublicationT,
    ],
):
    """Construct, publish and retire Hosted candidates through one factory."""

    def __init__(
        self,
        error: type[RuntimeError],
        make_runtime_selection: Callable[[], _HostedRuntimeSelection[ManagerT]],
        *,
        writable_type: type[_CanonicalWritableCandidateBinding[RecordT, ManagerT]],
        history_type: type[_HostedHistoryCandidate[DisplayT, _ResumeConstructionSourceT]],
        acquire_runtime_factory: Callable[[ManagerT, BootstrapServices], PackageProductRuntimeFactoryPort | None],
        construct_ordinary: _ConstructHostedRuntimeSession[ManagerT, _HostedWritableSessionT],
        load_resume_binding: Callable[[], Callable[..., _BackgroundResumeBindingT]],
        build_writable: Callable[[_HostedWritableSessionInputs[ManagerT]], _HostedWritableSessionT],
        project_writable: _ProjectHostedWritable[_HostedWritableSessionT, _HostedPublicationT],
        choice_tool: str,
        active_tools: list[str] | None,
        allowed_tools: list[str] | None,
        tool_policy: PolicyEvaluator | None,
        tools: list[ToolDefinition] | None,
        model: Model | ModelSelection | None,
        services_factory: Callable[[Path | None], BootstrapServices],
        workspace_environment: Callable[[_HostedScopeT], _HostedWorkspaceT] | None,
        runtime_factory: Callable[[ManagerT], PackageProductRuntimeFactoryPort] | None,
        stream_fn: StreamFn | None,
        output_capture_factory: ExecCaptureFactory | None,
        system_prompt: str | None,
    ) -> None:
        from .resource_tools import hosted_tool_selected

        self._error = error
        self._writable_type = writable_type
        self._history_type = history_type
        self._acquire_runtime_factory = acquire_runtime_factory
        self._construct_ordinary = construct_ordinary
        self._load_resume_binding = load_resume_binding
        self._build_writable = build_writable
        self._project_writable = project_writable
        self.tools = tools
        self.model = model
        self._writable_options = _HostedWritableSessionOptions(
            active_tool_names=active_tools, stream_fn=stream_fn, system_prompt=system_prompt,
            output_capture_factory=output_capture_factory,
        )
        self._workspace_environment = workspace_environment
        self._runtime_factory = runtime_factory
        self._allowed_tools = allowed_tools
        self._tool_policy = tool_policy
        self._services_factory = services_factory
        self._user_choice_enabled = hosted_tool_selected(choice_tool, active_tools, allowed_tools)
        self.runtime_selection = make_runtime_selection()
        self._accepting = True
        self._closed = False

    async def close(self) -> None:
        if not self._closed:
            self._accepting = False
            self.runtime_selection.close()
            self._closed = True

    def _require_accepting(self) -> None:
        if not self._accepting:
            raise self._error()

    def _bind_resume(
        self,
        source: _ResumeConstructionSourceT,
        workspace: _HostedWorkspaceOpening[_HostedWorkspaceT],
        open_services: Callable[[], BootstrapServices],
    ) -> _BackgroundResumeBindingT:
        """Construct a detached binding using this owner's admitted workspace and settings."""
        binding = self._load_resume_binding()
        return binding(
            source,
            services=open_services(),
            model=self.model,
            stream_fn=self._writable_options["stream_fn"],
            tools=self.tools,
            resource_tools=workspace.resource_tools,
            hosted_workspace=workspace.attached,
            workspace_policy=workspace.policy,
            user_choice_enabled=workspace.user_choice_enabled,
            output_capture_factory=self._writable_options["output_capture_factory"],
            product_owner_selection=self.runtime_selection,
        )

    async def create_session(
        self,
        *,
        binding_key: SessionBindingKeyV1,
        opaque_session_binding: object,
    ) -> _HostedPublicationT | DisplayT | _BackgroundResumeBindingT:
        """Choose the admitted construction route before taking a candidate owner."""
        self._require_accepting()
        candidate = require_hosted_construction_candidate(
            opaque_session_binding, binding_key,
            binding_types=(self._writable_type, self._history_type), error=self._error,
        )
        if isinstance(candidate, self._history_type) and not candidate.supports_writable_resume:
            return candidate.take_binding()
        workspace = await prepare_hosted_workspace_opening(
            cast(_HostedScopeT, candidate.record.scope), self._workspace_environment,
            active_tools=self._writable_options["active_tool_names"], allowed_tools=self._allowed_tools,
            user_choice_enabled=self._user_choice_enabled, tool_policy=self._tool_policy,
        )
        self._require_accepting()
        open_services = partial(self._services_factory, workspace.settings_cwd)
        if isinstance(candidate, self._history_type):
            source = candidate.take_resume_source()
            return await source._construct_hosted_resume(
                lambda current: self._bind_resume(current, workspace, open_services),
                require_accepting=self._require_accepting,
            )
        def publish_writable(
            session: _HostedWritableSessionT, identity: SessionIdentityV1,
            approval: InteractiveApprovalResolver, /, *, workspace: Path,
            resource_access: HostedResourceAccess, user_choice_enabled: bool,
        ) -> _HostedPublicationT:
            self._require_accepting()
            return self._project_writable(
                session, identity, approval, workspace=workspace,
                resource_access=resource_access, user_choice_enabled=user_choice_enabled,
            )

        writable = cast(_CanonicalWritableCandidateBinding[RecordT, ManagerT], candidate)
        return await writable.construct_hosted_session(
            workspace=workspace, tools=self.tools, allowed=self._allowed_tools, model=self.model,
            open_services=open_services,
            runtime_factory=self._runtime_factory, runtime_selection=self.runtime_selection,
            acquire_runtime_factory=self._acquire_runtime_factory,
            construct_ordinary=self._construct_ordinary,
            options=self._writable_options, build=self._build_writable, project=publish_writable,
        )


async def prepare_hosted_workspace_opening(
    scope: _HostedScopeT,
    workspace_environment: Callable[[_HostedScopeT], _HostedWorkspaceT] | None,
    *,
    active_tools: list[str] | None,
    allowed_tools: list[str] | None,
    user_choice_enabled: bool,
    tool_policy: PolicyEvaluator | None,
) -> _HostedWorkspaceOpening[_HostedWorkspaceT]:
    """Resolve the original workspace and its tool ceiling for either Session route."""
    from .resource_tools import (
        SESSION_FILES,
        AttachedWorkspacePolicy,
        hosted_tool_selected,
        workspace_tools_available,
    )

    attached = (
        await settled_io(workspace_environment, scope)
        if workspace_environment is not None else None
    )
    cwd = attached.cwd if attached is not None else scope.cwd
    workspace_tools = workspace_tools_available(attached)
    resource_tools = attached is not None and hosted_tool_selected(
        SESSION_FILES, active_tools, allowed_tools,
    )
    policy = AttachedWorkspacePolicy(tool_policy) if attached is not None else tool_policy
    settings_cwd = attached.project_cwd if attached is not None else cwd
    return _HostedWorkspaceOpening(
        attached, cwd, settings_cwd, resource_tools,
        user_choice_enabled and workspace_tools, policy,
    )


class _CanonicalOpenedCandidate(_OpenedCandidateView[RecordBindingT]):
    """A Product construction borrow whose claimed candidate still owns cleanup."""

    def __init__(self, binding: RecordBindingT) -> None:
        super().__init__(_session_binding_key(binding.record.identity), binding)

    async def close(self) -> None:
        return None


def open_canonical_transcript_candidate(
    candidate: ClaimedSessionCandidateV1,
    envelope: SessionIdentityEnvelopeV1,
    *,
    binding_types: tuple[type[RecordBindingT], ...],
    compatibility_id: str,
    error: type[RuntimeError],
) -> OpenedProductCandidateV1:
    binding = candidate.opaque_binding
    if type(binding) not in binding_types:
        raise error()
    selected = cast(RecordBindingT, binding)
    projection = selected.record.projection
    if (
        projection.reference != candidate.reference
        or projection.envelope != envelope
        or projection.envelope is None
        or projection.envelope.product_compatibility_id != compatibility_id
    ):
        raise error()
    return _CanonicalOpenedCandidate(selected)


class _CanonicalTranscriptCatalogMethods(
    _CanonicalTranscriptSourceMethods,
    Generic[RecordT, CandidateT, BindingInputT, ProductBindingT],
):
    _shared_store_views: ClassVar[bool] = False
    _hosted_identity: ClassVar[_CanonicalHostedIdentityPolicy]
    _scope_type: ClassVar[type[CanonicalTranscriptScope]]
    _hosted_record_type: Callable[..., RecordT]

    _catalog_error_type: ClassVar[type[RuntimeError]]
    _catalog_transcript_budget: ClassVar[int]
    _catalog_candidate_limit: ClassVar[int]
    _catalog_discovery_budget: ClassVar[int]
    _candidate_name_excluded: Callable[[str], bool] | None = None

    scopes: tuple[CanonicalTranscriptScope, ...]
    _records: dict[SessionCandidateRefV1, RecordT]
    _lock: asyncio.Lock
    _owned_factory: AgentTranscriptSessionFactory[BindingInputT, ProductBindingT] | None
    _pending_sessions: dict[int, AgentTranscriptLifecycleSession[ProductBindingT]]
    _legacy_transcript_factory: AgentTranscriptSessionFactory[
        BindingInputT, ProductBindingT
    ]
    _legacy_transcript_type: type[
        ProductTranscriptSession[BindingInputT, ProductBindingT]
    ]
    _owned_transcript_type: type[
        ProductTranscriptSession[BindingInputT, ProductBindingT]
    ]
    _closing: bool
    _loop: asyncio.AbstractEventLoop | None

    def _initialize_catalog(
        self,
        scopes: tuple[CanonicalTranscriptScope, ...],
        *,
        owned_transcripts: bool,
        store_state_root: Path | None,
        store_root_observed: threading.Event | None,
    ) -> None:
        AgentTranscriptSessionFactory.require_ownership_flags(owned_transcripts)
        AgentTranscriptSessionFactory.require_application_store(owned_transcripts, store_state_root)
        if not scopes or any(type(item) is not self._scope_type for item in scopes):
            raise ValueError("invalid hosted scope bindings")
        if len({item.scope for item in scopes}) != len(scopes):
            raise ValueError("duplicate hosted scope")
        self._validate_scope_roots(scopes)
        self.scopes = scopes
        self._records = {}
        self._lock = asyncio.Lock()
        self._owned_factory = (
            self._legacy_transcript_factory._for_owned_catalog(
                self._hosted_identity.product_id,
                store_state_root=store_state_root,
                store_root_observed=store_root_observed,
            ) if owned_transcripts else None
        )
        self._pending_sessions = {}
        self._closing = False
        self._loop = None

    def _validate_scope_roots(self, scopes: tuple[CanonicalTranscriptScope, ...]) -> None:
        if len({item.session_dir for item in scopes}) != len(scopes):
            raise ValueError("hosted scopes require distinct Session roots")

    @property
    def pending_sessions(
        self,
    ) -> tuple[AgentTranscriptLifecycleSession[ProductBindingT], ...]:
        return tuple(self._pending_sessions.values())

    def _product_id(self) -> str:
        return self._hosted_identity.product_id

    def _compatibility_id(self) -> str:
        return self._hosted_identity.compatibility_id

    def _catalog_error_class(self) -> type[RuntimeError]:
        return self._catalog_error_type

    def _maximum_transcript_bytes(self) -> int:
        return self._catalog_transcript_budget

    def _maximum_candidates(self) -> int:
        return self._catalog_candidate_limit

    def _discovery_bytes(self) -> int:
        return self._catalog_discovery_budget

    def _create_identity(self, request: SessionCreateRequestV1) -> str:
        return self._hosted_identity.create_identity(request)

    def _session_name(self, request: SessionCreateRequestV1) -> str:
        return self._hosted_identity.filename(self._create_identity(request))

    def _candidate_from_manager(
        self,
        record: RecordT,
        manager: ProductTranscriptSession[BindingInputT, ProductBindingT],
        *,
        created: bool = False,
    ) -> CandidateT:
        raise NotImplementedError

    def _product_header_metadata(self) -> Mapping[str, JSONValue]:
        raise NotImplementedError

    def _new_header_metadata(
        self,
        intent: SessionCreateIntentV1,
        scope: CanonicalTranscriptScope,
        session_id: str,
    ) -> dict[str, JSONValue]:
        return {
            **self._hosted_identity.header_metadata(intent, scope, session_id),
            **self._product_header_metadata(),
        }

    def _scope_for(self, request: SessionCreateRequestV1) -> CanonicalTranscriptScope:
        if (
            request.product_id != self._product_id()
            or request.requested_continuity_id is None
        ):
            raise self._catalog_error_class()()
        for scope in self.scopes:
            if (
                scope.discovery_scope is request.requested_scope
                and scope.fingerprint == request.creator_scope_id
            ):
                return scope
        raise self._catalog_error_class()()

    def _validate_open_record(self, record: RecordT) -> None:
        # The managed catalog adds a workspace/runtime fence on this route.
        return None

    def _display_identity(self, record: RecordT) -> SessionIdentityV1:
        return record.identity

    def _record_visible(self, record: RecordT) -> bool:
        return True

    def _record_compatible(self, record: RecordT) -> bool:
        envelope = record.projection.envelope
        return record.compatible and envelope is not None and (
            envelope.product_compatibility_id == self._compatibility_id()
        )

    def _record_available(self, record: RecordT) -> bool:
        return self._record_compatible(record)

    def _validate_records(self, records: list[RecordT]) -> None:
        """Reject ambiguous identities before filtering the visible records."""
        seen: dict[str, RecordT] = {}
        for record in records:
            session_id = record.identity.session_id
            previous = seen.get(session_id)
            if previous is not None and (
                not self._shared_store_views
                or previous.path != record.path
                or previous.header != record.header
                or previous.projection.envelope != record.projection.envelope
                or previous.projection.reference.revision != record.projection.reference.revision
                or previous.scope.scope is record.scope.scope
            ):
                raise self._catalog_error()
            seen[session_id] = record

    def _new_root_creation(self) -> bool:
        return False

    def _make_hosted_record(
        self,
        scope: CanonicalTranscriptScope,
        path: Path,
        revision: str,
        header: ConversationHeader,
        identity: SessionIdentityV1,
        compatibility: str,
        operation: str,
        *,
        compatible: bool = True,
    ) -> RecordT:
        projection = project_canonical_transcript_identity(
            scope, identity, revision,
            product_id=self._hosted_identity.product_id,
            compatibility_id=compatibility,
            format_id=self._hosted_identity.format_id,
        )
        return self._hosted_record_type(
            projection, identity, scope, path, operation, header, compatible,
        )

    def _project_catalog_record(
        self,
        scope: CanonicalTranscriptScope,
        path: Path,
        revision: str,
        header: ConversationHeader,
    ) -> RecordT | None:
        if header.metadata.get(self._hosted_identity.metadata_key) is None:
            return None
        identity, compatibility, operation = self._hosted_identity.header_identity(
            header, scope=scope.scope, fingerprint=scope.fingerprint,
            error=self._catalog_error_class(),
        )
        return self._make_hosted_record(scope, path, revision, header, identity, compatibility, operation)

    def _candidate_layout(self, directory: Path) -> AgentTranscriptFileLayout:
        return AgentTranscriptFileLayout(directory, excluded_candidate_name=self._candidate_name_excluded)

    def _header_read_context(self) -> tuple[bool, threading.Event | None]:
        return self._owned_factory is not None, None

    def _read_record(
        self, scope: CanonicalTranscriptScope, path: Path, *, discovery: bool = False
    ) -> RecordT | None:
        owned, observed = self._header_read_context()
        revision, header = read_canonical_transcript_header(
            scope.session_dir,
            path,
            owned=owned,
            discovery=discovery,
            root_observed=observed,
            maximum_bytes=self._maximum_transcript_bytes,
            error=self._catalog_error,
        )
        return self._project_catalog_record(scope, path, revision, header)

    @asynccontextmanager
    async def _current_discovered_record(
        self, reference: SessionCandidateRefV1,
    ) -> AsyncIterator[RecordT]:
        async with self._lock:
            self._accepting()
            record = self._records.get(reference)
            if record is None:
                raise self._catalog_error()
            self._require_source_revision(record.path, reference.revision)
            yield record

    def _admitted_scope(self, scope: SessionScopeV1, fingerprint: str) -> CanonicalTranscriptScope | None:
        return next(
            (item for item in self.scopes if item.scope is scope and item.fingerprint == fingerprint),
            None,
        )

    async def delete_session_history(self, identity: SessionIdentityV1) -> None:
        from loushang.harness.transcript.lifecycle import delete_agent_transcript_jsonl

        async with self._lock:
            self._accepting()
            scope = self._admitted_scope(identity.scope, identity.scope_fingerprint)
            if scope is None:
                raise self._catalog_error()
            path = self._hosted_identity.session_path(
                scope.session_dir, identity.session_id, error=self._catalog_error_class(),
            )
            record = await settled_io(self._read_record, scope, path)
            if record is None or record.identity != identity or not self._record_compatible(record):
                raise self._catalog_error()
            await delete_agent_transcript_jsonl(path, maintenance_owner=self._owned_factory)
            self._records = {
                key: value for key, value in self._records.items() if value.identity != identity
            }

    def _workspace_transcripts(self) -> tuple[Path, ...]:
        paths: list[Path] = []
        scopes = {scope.session_dir: scope for scope in self.scopes}
        for directory, scope in scopes.items():
            if directory != directory.resolve():
                raise self._catalog_error()
            if self._directory_revision(directory) is None:
                continue
            layout = self._candidate_layout(directory)
            scan = layout.scan_candidate_path_snapshot(layout.namespace, raise_on_error=True)
            if not scan.complete:
                raise self._catalog_error()
            paths.extend(
                path for path in scan.paths if self._read_record(scope, path) is not None
            )
        return tuple(paths)

    async def delete_workspace_history(self) -> None:
        from loushang.harness.transcript.lifecycle import delete_agent_transcript_jsonl

        async with self._lock:
            if not self._closing:
                for path in await settled_io(self._workspace_transcripts):
                    await delete_agent_transcript_jsonl(path, maintenance_owner=self._owned_factory)
                    self._records.clear()
        # Fence only after deletion has finished, then let retries settle
        # any original factory cleanup before removing the registration.
        await self.close()

    @staticmethod
    def _record_lifecycle_context(record: RecordT) -> AgentTranscriptLifecycleContext:
        return AgentTranscriptLifecycleContext(
            session_dir=record.scope.session_dir,
            cwd=str(record.scope.cwd),
            persist=True,
            header=record.header,
            session_file=record.path,
        )

    async def _open_legacy_record(self, record: RecordT) -> CandidateT:
        revision = self._source_revision
        error = self._catalog_error
        factory = self._legacy_transcript_factory
        manager_type = self._legacy_transcript_type
        candidate = self._candidate_from_manager
        if revision(record.path) != record.projection.reference.revision:
            raise error()
        context = self._record_lifecycle_context(record)
        manager = manager_type(lifecycle_session=await factory.restore_context(context))
        async with close_unpublished_candidate(lambda: manager.dispose_runtime_profile()):
            if (
                manager.header != record.header
                or revision(record.path) != record.projection.reference.revision
            ):
                raise error()
            return candidate(record, manager)

    def _on_loop(self) -> None:
        loop = asyncio.get_running_loop()
        if self._loop is None:
            self._loop = loop
        elif self._loop is not loop:
            raise self._catalog_error_class()()

    def _accepting(self) -> None:
        if self._owned_factory is not None:
            self._on_loop()
            if self._closing:
                raise self._catalog_error_class()()

    def fence(self) -> None:
        if self._owned_factory is not None:
            self._on_loop()
            self._closing = True
            self._owned_factory.fence()

    async def close(self) -> None:
        if self._owned_factory is None:
            return
        self._on_loop()
        failures: list[Exception] = []
        try:
            self.fence()
        except Exception as error:
            failures.append(error)
        async with self._lock:
            for session in self.pending_sessions:
                try:
                    await self._discard_session(session)
                except Exception as error:
                    failures.append(error)
            try:
                await self._owned_factory.close()
            except Exception as error:
                failures.append(error)
        if failures:
            raise failures[0]

    async def _discard_session(
        self, session: AgentTranscriptLifecycleSession[ProductBindingT]
    ) -> None:
        await session.dispose()
        self._pending_sessions.pop(id(session), None)

    async def _candidate_from_owned(
        self,
        session: AgentTranscriptLifecycleSession[ProductBindingT],
        scope: CanonicalTranscriptScope,
        *,
        expected: RecordT | None = None,
    ) -> CandidateT:
        self._pending_sessions[id(session)] = session
        try:
            self._accepting()
            manager = self._owned_transcript_type(lifecycle_session=session)
            assert manager.session_file is not None
            with session.sync_operation_scope():
                record = self._read_record(scope, manager.session_file)
            if (
                record is None
                or record.header != session.context.header
                or (expected is not None and record != expected)
            ):
                raise self._catalog_error_class()()
            self._validate_open_record(record)
            with session.sync_operation_scope():
                pass
            candidate = self._candidate_from_manager(
                record, manager, created=expected is None
            )
            self._accepting()
            self._pending_sessions.pop(id(session))
            return candidate
        except BaseException as error:
            try:
                await self._discard_session(session)
            except BaseException as cleanup_error:
                error.add_note(
                    f"owned catalog cleanup retained: {type(cleanup_error).__name__}"
                )
            raise

    async def _open(self, record: RecordT) -> CandidateT:
        self._validate_open_record(record)
        if self._owned_factory is None:
            return await self._open_legacy_record(record)
        self._require_source_revision(record.path, record.projection.reference.revision)
        context = self._record_lifecycle_context(record)
        session = await self._owned_factory.restore_context(context)
        return await self._candidate_from_owned(session, record.scope, expected=record)

    async def discover_sessions(
        self, scope: HostedSessionDiscoveryScopeV1, *, stop: Callable[[], bool]
    ) -> HostedSessionDiscoverySnapshotV1:
        self._accepting()
        if (
            type(scope) is not HostedSessionDiscoveryScopeV1
            or scope.product_id != self._product_id()
        ):
            raise ValueError("unadmitted discovery scope")
        selected = self._admitted_scope(scope.scope, scope.scope_fingerprint)
        if selected is None:
            raise ValueError("unadmitted discovery scope")
        cancelled = threading.Event()
        loop = asyncio.get_running_loop()
        completed: asyncio.Future[HostedSessionDiscoverySnapshotV1 | None] = (
            loop.create_future()
        )
        submitted = threading.Event()
        admitted = False

        def read() -> None:
            submitted.wait()
            if not admitted:
                return
            try:
                value = self._read_discovery(
                    selected, scope, lambda: cancelled.is_set() or stop()
                )
            except BaseException:
                value = None
            loop.call_soon_threadsafe(completed.set_result, value)

        try:
            loop.run_in_executor(None, read)
            admitted = True
        finally:
            submitted.set()
        while True:
            try:
                result = await asyncio.shield(completed)
                break
            except asyncio.CancelledError:
                cancelled.set()
        if cancelled.is_set():
            raise asyncio.CancelledError()
        if result is None:
            raise self._catalog_error_class()()
        self._accepting()
        return result

    def _read_discovery(
        self,
        admitted: CanonicalTranscriptScope,
        scope: HostedSessionDiscoveryScopeV1,
        stop: Callable[[], bool],
    ) -> HostedSessionDiscoverySnapshotV1:
        deadline = time.monotonic() + 5

        def stopped() -> bool:
            return stop() or time.monotonic() >= deadline

        if stopped():
            return HostedSessionDiscoverySnapshotV1(
                scope, (), False, omitted_count_exact=False
            )
        before = self._directory_revision(admitted.session_dir)
        if before is None:
            return HostedSessionDiscoverySnapshotV1(scope, (), True)
        layout = self._candidate_layout(admitted.session_dir)
        scan = layout.scan_candidate_path_snapshot(
            layout.namespace,
            max_candidates=self._maximum_candidates(),
            should_stop=stopped,
            raise_on_error=True,
        )
        budget = SessionDiscoveryReadBudget(
            remaining_candidates=self._maximum_candidates(),
            remaining_bytes=self._discovery_bytes(),
        )
        complete, omitted, duplicate = (scan.complete, 0, False)
        rows: dict[str, SessionDiscoveryCandidateV1] = {}
        seen: set[str] = set()
        for path in scan.paths:
            if stopped() or not budget.reserve(candidates=1, bytes_=64 * 1024):
                complete = False
                break
            try:
                record = self._read_record(admitted, path, discovery=True)
            except (OSError, ValueError, self._catalog_error_class()):
                complete, omitted = (False, omitted + 1)
                continue
            if record is None:
                omitted += 1
                continue
            identity = self._display_identity(record)
            if identity.session_id in seen:
                duplicate, omitted = (True, omitted + 1)
                continue
            seen.add(identity.session_id)
            if not self._record_visible(record):
                continue
            compatible = self._record_compatible(record)
            rows[identity.session_id] = SessionDiscoveryCandidateV1(
                identity,
                f"Session {identity.session_id[:12]}",
                SessionCompatibilityV1.COMPATIBLE
                if compatible
                else SessionCompatibilityV1.UNSUPPORTED,
                SessionAvailabilityV1.AVAILABLE
                if self._record_available(record)
                else SessionAvailabilityV1.UNAVAILABLE,
            )
        if self._directory_revision(admitted.session_dir) != before or stopped():
            complete = False
        candidates = tuple((rows[key] for key in sorted(rows)))
        if not complete or duplicate:
            availability = (
                SessionAvailabilityV1.UNAVAILABLE
                if complete
                else SessionAvailabilityV1.UNVERIFIED
            )
            candidates = tuple(
                (replace(row, availability=availability) for row in candidates)
            )
        return HostedSessionDiscoverySnapshotV1(
            scope, candidates, complete, omitted, complete
        )

    async def list_identities(
        self, scopes: tuple[SessionDiscoveryScope, ...], *, limit: int
    ) -> tuple[SessionIdentityProjectionV1, ...]:
        self._accepting()
        if type(limit) is not int or not 1 <= limit <= self._maximum_candidates():
            raise self._catalog_error_class()()
        selected = tuple(
            (item for item in self.scopes if item.discovery_scope in scopes)
        )
        if len(selected) != len(scopes):
            raise self._catalog_error_class()()
        async with self._lock:
            self._accepting()
            records: list[RecordT] = []
            for scope in selected:
                before = self._directory_revision(scope.session_dir)
                if before is None:
                    continue
                layout = self._candidate_layout(scope.session_dir)
                snapshot = layout.scan_candidate_path_snapshot(
                    layout.namespace,
                    max_candidates=self._maximum_candidates(),
                    raise_on_error=True,
                )
                if not snapshot.complete:
                    raise self._catalog_error_class()()
                budget = SessionDiscoveryReadBudget(
                    remaining_candidates=self._maximum_candidates(),
                    remaining_bytes=32 * 1024 * 1024,
                )
                for path in snapshot.paths:
                    if not budget.reserve(candidates=1, bytes_=64 * 1024):
                        raise self._catalog_error_class()()
                    record = self._read_record(scope, path)
                    if record is not None:
                        records.append(record)
                if self._directory_revision(scope.session_dir) != before:
                    raise self._catalog_error_class()()
            self._validate_records(records)
            records = [record for record in records if self._record_visible(record)]
            if len(records) > limit:
                raise self._catalog_error_class()()
            selected_sources = {scope.source_id for scope in selected}
            self._records = {
                reference: record
                for reference, record in self._records.items()
                if reference.source_id not in selected_sources
            }
            self._records.update(
                ((record.projection.reference, record) for record in records)
            )
            return tuple((record.projection for record in records))

    async def open_candidate(self, reference: SessionCandidateRefV1) -> CandidateT:
        self._accepting()
        async with self._lock:
            self._accepting()
            record = self._records.get(reference)
            if record is None:
                raise self._catalog_error_class()()
            return await self._open(record)

    async def find_created_candidate(
        self, request: SessionCreateRequestV1
    ) -> CandidateT | None:
        self._accepting()
        async with self._lock:
            self._accepting()
            return await self._find(request)

    async def _find(self, request: SessionCreateRequestV1) -> CandidateT | None:
        scope = self._scope_for(request)
        path = scope.session_dir / self._session_name(request)
        if not path.exists() and (not path.is_symlink()):
            return None
        record = self._read_record(scope, path)
        if (
            record is None
            or record.operation_id != request.operation_id
            or record.identity.continuity_id != request.requested_continuity_id
            or (record.projection.envelope is None)
            or (
                record.projection.envelope.product_compatibility_id
                != self._compatibility_id()
            )
        ):
            raise self._catalog_error_class()()
        return await self._open(record)

    async def create_candidate(self, intent: SessionCreateIntentV1) -> CandidateT:
        self._accepting()
        if intent.product_compatibility_id != self._compatibility_id():
            raise self._catalog_error_class()()
        async with self._lock:
            self._accepting()
            existing = await self._find(intent.request)
            if existing is not None:
                return existing
            scope = self._scope_for(intent.request)
            session_id = self._create_identity(intent.request)
            header_metadata = self._new_header_metadata(intent, scope, session_id)
            if self._owned_factory is not None:
                session = await self._owned_factory.new(
                    session_dir=scope.session_dir,
                    cwd=str(scope.cwd),
                    session_id=session_id,
                    additional_header_metadata=header_metadata,
                    defer_materialization=False,
                    create_root=self._new_root_creation(),
                )
                return await self._candidate_from_owned(session, scope)
            try:
                manager = await self._legacy_transcript_type.new(
                    session_dir=scope.session_dir,
                    cwd=str(scope.cwd),
                    session_id=session_id,
                    additional_header_metadata=header_metadata,
                    defer_materialization=False,
                )
            except Exception:
                recovered = await self._find(intent.request)
                if recovered is None:
                    raise self._catalog_error_class()() from None
                return recovered
            async with close_unpublished_candidate(lambda: manager.dispose_runtime_profile()):
                assert manager.session_file is not None
                record = self._read_record(scope, manager.session_file)
                if record is None:
                    raise self._catalog_error_class()()
                return self._candidate_from_manager(record, manager, created=True)


class _CanonicalResumeHistoryCatalog(
    _CanonicalTranscriptCatalogMethods[RecordT, CandidateT, BindingInputT, ProductBindingT],
    Generic[
        RecordT, CandidateT, BindingInputT, ProductBindingT,
        HeaderProjectionT, HistoryT, BindingT, RecordBindingT,
    ],
):
    """Open detached history and transfer the original Writer through its Catalog."""

    _history_header: Callable[[ConversationHeader], HeaderProjectionT]
    _candidate_type: Callable[[RecordT, RecordBindingT, type[RuntimeError], int], CandidateT]
    _history_candidate_binding_type: Callable[..., RecordBindingT]
    _writable_candidate_binding_type: Callable[..., RecordBindingT]

    def _wrap_candidate(self, record: RecordT, binding: RecordBindingT) -> CandidateT:
        return self._candidate_type(
            record, binding, self._catalog_error_class(), self._maximum_transcript_bytes(),
        )

    def _candidate_from_manager(
        self,
        record: RecordT,
        manager: ProductTranscriptSession[BindingInputT, ProductBindingT],
        *,
        created: bool = False,
    ) -> CandidateT:
        return self._wrap_candidate(
            record, self._writable_candidate_binding_type(record, manager, created=created),
        )

    def _read_history_snapshot(
        self, path: Path, *, max_bytes: int, selected_leaf_id: str | None,
    ) -> HistoryT:
        raise NotImplementedError

    def _history_display_factory(self) -> Callable[[SessionIdentityV1, HistoryT], BindingT]:
        raise NotImplementedError

    async def _open_existing_history(self, reference: SessionCandidateRefV1) -> CandidateT:
        return await self.open_history_candidate(
            reference, max_bytes=self._maximum_transcript_bytes(),
        )

    async def preview_history_header(
        self, reference: SessionCandidateRefV1,
    ) -> HeaderProjectionT:
        """Inspect a discovered Header without claiming its writable candidate."""
        self._accepting()
        async with self._current_discovered_record(reference) as record:
            preview = self._history_header(record.header)
            self._require_source_revision(record.path, reference.revision)
            return preview

    async def preview_history_snapshot(
        self, reference: SessionCandidateRefV1, *, max_bytes: int,
        selected_leaf_id: str | None = None,
    ) -> HistoryT:
        """Read bounded history from a discovered candidate without acquiring a Writer."""
        self._accepting()
        async with self._current_discovered_record(reference) as record:
            path = record.path
        history = await settled_io(
            self._read_history_snapshot, path,
            max_bytes=max_bytes, selected_leaf_id=selected_leaf_id,
        )
        self._accepting()
        self._require_source_revision(record.path, reference.revision)
        if (
            transcript_fingerprint_revision(history.source_fingerprint) != reference.revision
            or history.header_preview.header != record.header
        ):
            raise self._catalog_error()
        return history

    async def _preview_history_outcome(
        self, reference: SessionCandidateRefV1, query: _HistoryQueryT, *,
        query_type: type[_HistoryQueryT], invalid_query: str,
        max_bytes: int, selected_leaf_id: str | None,
        observe: Callable[[HistoryT, _HistoryQueryT], _HistoryOutcomeT],
    ) -> _HistoryOutcomeT:
        """Observe exact model evidence from the current read-only source."""
        if type(query) is not query_type:
            raise TypeError(invalid_query)
        history = await self.preview_history_snapshot(
            reference, max_bytes=max_bytes, selected_leaf_id=selected_leaf_id,
        )
        return observe(history, query)

    async def open_history_binding(
        self, reference: SessionCandidateRefV1, *, max_bytes: int,
        selected_leaf_id: str | None = None,
    ) -> BindingT:
        """Bind the display to the exact discovered identity and source revision."""
        bind = self._history_display_factory()
        history = await self.preview_history_snapshot(
            reference, max_bytes=max_bytes, selected_leaf_id=selected_leaf_id,
        )
        async with self._current_discovered_record(reference) as record:
            identity = record.identity
        return bind(identity, history)

    async def open_history_candidate(
        self, reference: SessionCandidateRefV1, *, max_bytes: int,
        selected_leaf_id: str | None = None,
    ) -> CandidateT:
        """Open detached history through the original claim and Writer factory."""
        binding = await self.open_history_binding(
            reference, max_bytes=max_bytes, selected_leaf_id=selected_leaf_id,
        )
        async with close_unpublished_candidate(binding.close):
            async with self._current_discovered_record(reference) as record:
                owned = self._owned_factory
                return self._wrap_candidate(
                    record,
                    self._history_candidate_binding_type(
                        record, binding, self._accepting,
                        manager_type=(self._owned_transcript_type if owned is not None
                                      else self._legacy_transcript_type),
                        writer_factory=owned or self._legacy_transcript_factory,
                    ),
                )


class _HostedOwnedTranscript:
    """Use AppHost's identity and catalog for owned transcript operations."""

    __slots__ = ()
    _hosted_catalog_error: ClassVar[type[RuntimeError]]

    async def publish_index_summary(self) -> None:
        # Hosted discovery reads canonical headers and does not need the cache.
        return None

    async def fork(self, leaf_id: str) -> Self:
        # The generic transcript fork cannot issue the hosted clone identity.
        raise self._hosted_catalog_error()


_ManagedScopeT = TypeVar("_ManagedScopeT", bound=CanonicalTranscriptScope, covariant=True)


class _ManagedScopeFactory(Protocol[_ManagedScopeT]):
    def __call__(
        self, scope: SessionScopeV1, session_dir: Path, cwd: Path, /, *,
        workspace_id: str | None, historical_origin: bool,
    ) -> _ManagedScopeT: ...


class _ManagedCanonicalTranscriptCatalogMethods(
    _TranscriptStoreCatalogObservations,
    _CanonicalTranscriptCatalogMethods[
        RecordT, CandidateT, BindingInputT, ProductBindingT
    ],
):
    _shared_store_views = True
    _managed_continuity_domain: ClassVar[str]
    _managed_legacy_fingerprint: Callable[[SessionScopeV1, Path, str], str]

    _root_initialization: bool
    _root_observed: threading.Event

    def _prepare_managed_scopes(
        self, *, session_root: Path, workspace: Path, initialize_session_root: bool,
        store_state_root: Path | None, workspace_id: str | None, historical_origin: bool,
        make_scope: _ManagedScopeFactory[_ManagedScopeT],
    ) -> tuple[_ManagedScopeT, ...]:
        self._initialize_managed_store(
            store_state_root, initialize_session_root=initialize_session_root,
        )
        return tuple(
            make_scope(
                scope, session_root, workspace,
                workspace_id=workspace_id, historical_origin=historical_origin,
            )
            for scope in (SessionScopeV1.CWD, SessionScopeV1.USER_HOME)
        )

    def _validate_scope_roots(self, scopes: tuple[CanonicalTranscriptScope, ...]) -> None:
        if len({scope.session_dir for scope in scopes}) != 1 or len({scope.cwd for scope in scopes}) != 1:
            raise ValueError("managed views require one canonical root and workspace")

    def _validate_managed_header(self, header: ConversationHeader) -> None:
        factory = self._owned_factory
        assert factory is not None
        factory._restored_binding_input(header, persist=True)

    def _project_catalog_record(
        self, scope: CanonicalTranscriptScope, path: Path, revision: str,
        header: ConversationHeader,
    ) -> RecordT | None:
        identity, compatibility, operation = self._managed_record_identity(scope, header)
        compatible = True
        try:
            self._validate_managed_header(header)
        except (TypeError, ValueError):
            compatible = False
        return self._make_hosted_record(
            scope, path, revision, header, identity, compatibility, operation, compatible=compatible,
        )

    def _managed_record_identity(
        self,
        scope: CanonicalTranscriptScope,
        header: ConversationHeader,
    ) -> tuple[SessionIdentityV1, str, str]:
        """Recognize both original Hosted creates and ordinary shared-store histories."""
        metadata_key = self._hosted_identity.metadata_key
        error = self._catalog_error_class()
        cwd = header.metadata.get("cwd")
        if (
            type(cwd) is not str or not cwd or "\x00" in cwd
            or not os.path.isabs(cwd) or cwd.startswith("//") or os.path.normpath(cwd) != cwd
        ):
            raise error()
        try:
            cwd.encode("utf-8")
        except UnicodeError:
            raise error() from None
        if metadata_key in header.metadata:
            raw = header.metadata[metadata_key]
            if not isinstance(raw, Mapping):
                raise error()
            try:
                original = SessionScopeV1(raw.get("scope"))
            except (TypeError, ValueError):
                raise error() from None
            workspace_id = scope.workspace_id
            if workspace_id is None:
                fingerprint = self._managed_legacy_fingerprint(original, scope.session_dir, cwd)
            else:
                validate_canonical_transcript_scope(
                    original, scope.session_dir, scope.cwd, historical_origin=scope.historical_origin,
                )
                fingerprint = _registered_workspace_fingerprint(
                    original, workspace_id, namespace=self._hosted_identity.workspace_namespace,
                )
            return read_canonical_create_identity(
                header, scope=original, fingerprint=fingerprint,
                product_id=self._product_id(), metadata_key=metadata_key,
                create_identity=self._create_identity, error=error,
            )
        try:
            session_id = header.conversation_id
            if "\x00" in session_id:
                raise ValueError("invalid canonical identity")
            product_id = self._product_id()
            continuity = sha256(
                "\x00".join(
                    (self._managed_continuity_domain, product_id, str(scope.session_dir), session_id)
                ).encode("utf-8")
            ).hexdigest()
            identity = SessionIdentityV1(
                product_id, continuity, session_id, SessionScopeV1.USER_HOME,
                self._managed_legacy_fingerprint(SessionScopeV1.USER_HOME, scope.session_dir, cwd),
            )
        except (ValueError, UnicodeError):
            raise error() from None
        return identity, self._compatibility_id(), ""

    def _record_available(self, record: RecordT) -> bool:
        return self._record_compatible(record) and record.header.metadata.get("cwd") == str(record.scope.cwd)

    def _record_visible(self, record: RecordT) -> bool:
        # Run duplicate detection over all records before applying the display filter.
        return record.scope.scope is SessionScopeV1.USER_HOME or record.header.metadata.get("cwd") == str(record.scope.cwd)

    def _validate_open_record(self, record: RecordT) -> None:
        if not self._record_available(record):
            raise self._catalog_error_class()()

    def _display_identity(self, record: RecordT) -> SessionIdentityV1:
        # Keep the candidate's original identity while projecting the admitted view.
        return replace(record.identity, scope=record.scope.scope, scope_fingerprint=record.scope.fingerprint)

    def _initialize_managed_store(
        self, store_state_root: Path | None, *, initialize_session_root: bool
    ) -> None:
        if type(initialize_session_root) is not bool:
            raise TypeError("invalid Session root initialization grant")
        if store_state_root is not None and initialize_session_root:
            raise ValueError("store admission cannot be combined with a root creation grant")
        # A caller must have established first-initialization authority.
        self._root_initialization = initialize_session_root
        self._initialize_store_observations(store_state_root)

    def _header_read_context(self) -> tuple[bool, threading.Event | None]:
        return True, self._root_observed

    def _accepting(self) -> None:
        super()._accepting()
        if os.path.lexists(self.scopes[0].session_dir):
            self._root_observed.set()
        if self._root_observed.is_set():
            self._root_initialization = False

    def _new_root_creation(self) -> bool:
        grant, self._root_initialization = (self._root_initialization, False)
        return grant and (not self._root_observed.is_set())

    async def discover_sessions(
        self, scope: HostedSessionDiscoveryScopeV1, *, stop: Callable[[], bool]
    ) -> HostedSessionDiscoverySnapshotV1:
        self._accepting()
        with self._store_probe_lock:
            if (
                self._store_probes_fenced
                or self._store_active_reads >= self._maximum_store_observations()
            ):
                raise self._catalog_error_class()()
            self._store_active_reads += 1
        try:
            return await super().discover_sessions(scope, stop=stop)
        finally:
            with self._store_probe_lock:
                self._store_active_reads -= 1

    def fence(self) -> None:
        self._on_loop()
        try:
            super().fence()
        finally:
            with self._store_probe_lock:
                self._store_probes_fenced = True

    async def close(self) -> None:
        self._on_loop()
        failures: list[Exception] = []
        try:
            await super().close()
        except Exception as error:
            failures.append(error)
        if self._store_state_root is not None:
            try:
                await settled_io(self._close_store_probes)
            except Exception as error:
                failures.append(error)
        if failures:
            raise failures[0]


class _CanonicalTranscriptCandidate(
    _CanonicalTranscriptSourceMethods, Generic[RecordT, BindingT]
):
    _record: RecordT
    _binding: BindingT
    _claimed: bool
    _closed: bool

    def __init__(
        self, record: RecordT, binding: BindingT, error: type[RuntimeError],
        transcript_byte_budget: int,
    ) -> None:
        self._record = record
        self._binding = binding
        self._candidate_error = error
        self._transcript_byte_budget = transcript_byte_budget
        self._claimed = False
        self._closed = False

    def _catalog_error_class(self) -> type[RuntimeError]:
        return self._candidate_error

    def _maximum_transcript_bytes(self) -> int:
        return self._transcript_byte_budget

    @property
    def projection(self) -> SessionIdentityProjectionV1:
        return self._record.projection

    async def verify_current(self) -> None:
        if self._closed:
            raise self._catalog_error_class()()
        if isinstance(self._binding, _CanonicalHistoryCandidateBinding):
            self._binding.require_current_source()
        else:
            self._require_source_revision(self._record.path, self.projection.reference.revision)

    async def claim(self) -> _CanonicalClaimedCandidate[BindingT]:
        await self.verify_current()
        if self._claimed:
            raise self._catalog_error_class()()
        self._claimed = True
        return _CanonicalClaimedCandidate(self.projection.reference, self._binding)

    async def close(self) -> None:
        self._closed = True
        if not self._claimed:
            await self._binding.close()


def _workspace_edit_error(error: ValueError) -> AppServiceError:
    code = {
        "workspace_path_not_found": AppErrorCodeV1.NOT_FOUND,
        "workspace_path_missing": AppErrorCodeV1.NOT_FOUND,
        "workspace_path_permission_denied": AppErrorCodeV1.PERMISSION_DENIED,
        "workspace_path_unsafe": AppErrorCodeV1.PERMISSION_DENIED,
    }.get(str(error), AppErrorCodeV1.INVALID_REQUEST)
    return AppServiceError(code)


class _WorkspaceSessionCatalogPort(SessionIdentityCatalogPortV1, Protocol):
    @property
    def scopes(self) -> tuple[CanonicalTranscriptScope, ...]: ...
    @property
    def pending_sessions(self) -> tuple[object, ...]: ...
    async def discover_sessions(
        self, scope: HostedSessionDiscoveryScopeV1, *, stop: Callable[[], bool]
    ) -> HostedSessionDiscoverySnapshotV1: ...
    def _catalog_error_class(self) -> type[RuntimeError]: ...
    def _maximum_transcript_bytes(self) -> int: ...
    async def open_history_candidate(
        self, reference: SessionCandidateRefV1, *, max_bytes: int,
    ) -> SessionCandidateLeaseV1: ...
    async def preview_history_snapshot(
        self, reference: SessionCandidateRefV1, *, max_bytes: int
    ) -> _ResumeWriterHistory: ...
    async def delete_session_history(self, identity: SessionIdentityV1) -> None: ...
    async def delete_workspace_history(self) -> None: ...
    def fence(self) -> None: ...
    async def close(self) -> None: ...


WorkspaceCatalogT = TypeVar("WorkspaceCatalogT", bound=_WorkspaceSessionCatalogPort)


_WorkspaceRuntimeT = TypeVar("_WorkspaceRuntimeT")


class _WorkspaceTranscriptCatalogMethods(Generic[WorkspaceCatalogT, _HostedScopeT]):
    """Coordinate workspace registration and retained transcript catalogs.

    Products supply the concrete catalog and scope factories.
    The registry and child catalogs keep their own storage lifetimes.
    """

    registry: HostWorkspaceRegistryPort
    _catalogs: dict[Path, WorkspaceCatalogT]
    _logical_catalogs: dict[str, Path]
    _root: Path
    _state: Path
    _loaded: bool
    _closed: bool
    _model: Model | ModelSelection | None
    _workspace_product_id: ClassVar[str]
    _workspace_scope_factory: Callable[..., _HostedScopeT]
    _native_catalog_factory: Callable[[tuple[_HostedScopeT, ...]], WorkspaceCatalogT]
    _managed_catalog_factory: Callable[..., WorkspaceCatalogT]
    _preview_workspace_models: Callable[
        [Path | None, Model | ModelSelection | None],
        tuple[Model | None, list[Model], ThinkingLevel | None],
    ]

    def __init__(
        self, registry: HostWorkspaceRegistryPort, session_root: Path, store_state_root: Path,
        *, model: Model | ModelSelection | None = None,
    ):
        self.registry = registry
        self._model = model
        self._root = session_root
        self._state = store_state_root
        self._catalogs = {}
        self._logical_catalogs = {}
        self._loaded = False
        self._closed = False

    @classmethod
    def _for_managed_application(
        cls, application_root: Path, session_root: Path, store_state_root: Path | None,
        *, model: Model | ModelSelection | None = None,
    ) -> Self:
        """Bind the managed layout to the same workspace catalog and registry."""
        from ..managed.workspaces import WorkspaceRegistry

        deployment_root = application_root.parent
        return cls(
            WorkspaceRegistry(deployment_root / "workspaces"),
            session_root, store_state_root or deployment_root / "session-stores",
            model=model,
        )

    def _create_catalog(
        self, path: Path, workspace_id: str | None = None
    ) -> WorkspaceCatalogT:
        leaf = workspace_id or sha256(str(path).encode()).hexdigest()
        historical = workspace_id is None
        roots = self._workspace_transcript_roots(leaf, historical=historical)
        if self._native_workspace_transcripts:
            scopes = tuple(
                self._workspace_scope_factory(
                    scope, root, path, workspace_id=workspace_id, historical_origin=historical,
                )
                for scope, root in zip(
                    (SessionScopeV1.CWD, SessionScopeV1.USER_HOME), roots, strict=True,
                )
            )
            return self._native_catalog_factory(scopes)
        (root,) = roots
        return self._managed_catalog_factory(
            session_root=root, workspace=path, store_state_root=self._state,
            workspace_id=workspace_id, historical_origin=historical,
        )

    def admits(self, scope) -> bool:
        return not self._closed and any(
            scope.product_id == self._workspace_product_id
            and item.scope is scope.scope
            and item.fingerprint == scope.scope_fingerprint
            for item in self.scopes
        )

    @property
    def _native_workspace_transcripts(self) -> bool:
        return sys.platform in {"win32", "darwin"}

    def _workspace_transcript_roots(self, leaf: str, *, historical: bool = False) -> tuple[Path, ...]:
        root = self._root / "workspaces" / leaf
        if self._native_workspace_transcripts:
            return tuple(root / scope.value for scope in (SessionScopeV1.CWD, SessionScopeV1.USER_HOME))
        if historical:
            previous = self._root / leaf
            # A surviving witness preserves the original root even without the data.
            if self._retained_transcript_root(previous):
                return (previous,)
        return (root,)

    def _retained_logical_store(self, workspace_id: str) -> bool:
        return any(
            self._retained_transcript_root(root)
            for root in self._workspace_transcript_roots(workspace_id)
        )

    def _retained_transcript_root(self, root: Path) -> bool:
        return os.path.lexists(root) or (
            not self._native_workspace_transcripts
            and os.path.lexists(TranscriptStoreAdmission(root, state_root=self._state).witness_root)
        )

    def _capture_runtime_workspace(
        self,
        scope: CanonicalTranscriptScope,
        *,
        construct: Callable[
            [
                Path, Path, Path | None, Path | None, tuple[Path, ...], tuple[Path, ...],
                Callable[[], tuple[Path, ...]], Callable[[], Path | None],
            ],
            _WorkspaceRuntimeT,
        ],
        unavailable: type[Exception],
    ) -> _WorkspaceRuntimeT:
        """Resolve the admitted scope and freeze the workspace paths before handoff."""
        workspace = next(
            (
                item for item in self.registry.workspaces()
                if item.id == scope.workspace_id or scope.cwd in item.legacy_origins
            ),
            None,
        )
        if workspace is None:
            raise unavailable()
        paths = capture_workspace_runtime_paths(self.registry, workspace)
        legacy_origin = next(iter(workspace.legacy_origins), None)
        anchor_id = workspace.id
        if workspace.default:
            legacy_origin = scope.cwd if scope.cwd in workspace.legacy_origins else None
            if legacy_origin is not None:
                anchor_id = scope.fingerprint[:32]
        anchor = self.registry.session_context(anchor_id)
        private_roots = tuple(
            path for path in (self._root, self._state, anchor.parent.parent) if path.is_dir()
        )
        return construct(
            paths.project_cwd or anchor, anchor, legacy_origin, paths.project_cwd,
            paths.roots, private_roots, paths.current_roots, paths.current_default,
        )

    async def _open_workspace_candidate(
        self, catalog: WorkspaceCatalogT, reference: SessionCandidateRefV1,
    ) -> SessionCandidateLeaseV1:
        if self._native_workspace_transcripts:
            return await catalog.open_candidate(reference)
        return await catalog.open_history_candidate(
            reference, max_bytes=catalog._maximum_transcript_bytes(),
        )

    async def _inspect_workspace(
        self, path: Path, catalog: WorkspaceCatalogT,
        scope: CanonicalTranscriptScope, session_id: str | None,
    ) -> dict[str, object]:
        report = await settled_io(inspect_workspace, path)
        if report["git"] is not None or not session_id:
            return report
        try:
            candidates = await catalog.list_identities((scope.discovery_scope,), limit=128)
            matches = [
                item.reference for item in candidates
                if item.envelope is not None and item.envelope.session_id == session_id
            ]
            if len(matches) == 1:
                history = await catalog.preview_history_snapshot(
                    matches[0], max_bytes=catalog._maximum_transcript_bytes()
                )
                report.update(inspect_session_changes(path, (entry.payload for entry in history.selected_records)))
        except (catalog._catalog_error_class(), OSError, ValueError):
            report["limited"] = True
        return report

    async def load(self) -> None:
        if self._loaded:
            return
        await settled_io(self.registry.open)
        origins = await settled_io(self.registry.list)
        for origin in origins:
            self._add(origin)
        for workspace in await settled_io(self.registry.workspaces):
            if self._retained_logical_store(workspace.id):
                await self._logical_catalog(workspace)
        self._loaded = True

    async def _logical_catalog(self, workspace: Workspace) -> WorkspaceCatalogT:
        path = self._logical_catalogs.get(workspace.id)
        if path is None:
            path = await settled_io(self.registry.session_context, workspace.id)
            self._catalogs[path] = self._create_catalog(path, workspace.id)
            self._logical_catalogs[workspace.id] = path
        return self._catalogs[path]

    def _workspace_mux_name(self, workspace: Workspace) -> str:
        if workspace.default:
            return TEMPORARY_MUX
        if workspace.legacy_origins:
            return project_mux_name(str(workspace.legacy_origins[0]))
        return f"ws-{workspace.id}"

    async def _logical_info(self, item: Workspace) -> WorkspaceInfoV1:
        scope = (await self._logical_catalog(item)).scopes[0]
        links = []
        for link in item.paths:
            status = await settled_io(self.registry.path_status, link)
            links.append({"id": link.id, "alias": link.alias, "path": str(link.path), "status": status})
        return WorkspaceInfoV1(str(scope.cwd), scope.scope, scope.fingerprint, workspace={
            "id": item.id, "name": item.name, "paths": links, "default": item.default,
            "defaultPathId": item.default_path_id, "muxName": self._workspace_mux_name(item),
        })

    async def _available_default_path(self, item: Workspace) -> WorkspacePath | None:
        link = item.default_path
        if link is not None and await settled_io(self.registry.path_status, link) == "available":
            return link
        return None

    async def _workspace_by_id(self, workspace_id: str) -> Workspace:
        try:
            return await settled_io(self.registry.workspace, workspace_id)
        except ValueError:
            raise AppServiceError(AppErrorCodeV1.NOT_FOUND) from None

    async def _owned_workspace_catalogs(self, item: Workspace) -> tuple[WorkspaceCatalogT, ...]:
        if self._closed or item.default:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        logical = await self._logical_catalog(item)
        return (logical, *(self._add(origin) for origin in item.legacy_origins))

    async def workspace_deletion_scopes(self, workspace_id: str) -> frozenset[str]:
        item = await self._workspace_by_id(workspace_id)
        catalogs = await self._owned_workspace_catalogs(item)
        return frozenset(scope.fingerprint for catalog in catalogs for scope in catalog.scopes)

    async def _logical_workspace(self, request: WorkspaceRequestV1) -> WorkspaceResultV1:
        action = request.action
        if action == "workspaces":
            records = await settled_io(self.registry.workspaces)
            return WorkspaceResultV1(tuple([await self._logical_info(item) for item in records]))
        if action == "create-workspace":
            assert request.name is not None
            try:
                created = await settled_io(
                    self.registry.create_workspace, request.name, path=request.path, alias=request.alias,
                )
            except ValueError as error:
                raise _workspace_edit_error(error) from error
            return WorkspaceResultV1((await self._logical_info(created),))
        workspace_id = request.workspace_id
        assert workspace_id is not None
        item = await self._workspace_by_id(workspace_id)
        if action in {"inspect-workspace", "preview-workspace"}:
            link = await self._available_default_path(item)
            if link is None:
                raise AppServiceError(AppErrorCodeV1.NOT_FOUND)
            fingerprint = (
                request.preview.scope_fingerprint if request.preview is not None else request.scope_fingerprint
            )
            catalog = await self._logical_catalog(item)
            if fingerprint is not None and catalog.scopes[0].fingerprint != fingerprint:
                legacy = next((self._catalogs[origin] for origin in item.legacy_origins
                               if self._catalogs[origin].scopes[0].fingerprint == fingerprint), None)
                if legacy is None:
                    raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)
                catalog = legacy
            if action == "inspect-workspace":
                return await self._inspect_workspace_result(link.path, catalog, request.session_id)
            assert request.preview is not None
            return await self._read_workspace_preview(link.path, catalog, request.preview)
        if action == "delete-workspace":
            if item.default or item.legacy_origins:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            catalog = await self._logical_catalog(item)
            if self._retained_logical_store(workspace_id):
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            await settled_io(self.registry.delete_workspace, workspace_id)
            # Keep ownership until close settles, including shutdown retry.
            await catalog.close()
            path = self._logical_catalogs.pop(workspace_id)
            self._catalogs.pop(path)
            return WorkspaceResultV1(())
        if action == "delete-workspace-with-history":
            catalogs = await self._owned_workspace_catalogs(item)
            try:
                for catalog in catalogs:
                    await catalog.delete_workspace_history()
                await settled_io(self.registry.delete_workspace, workspace_id, history_deleted=True)
            except Exception as error:
                raise AppServiceError(AppErrorCodeV1.CLEANUP_INCOMPLETE) from error
            self._catalogs.pop(self._logical_catalogs.pop(workspace_id))
            for origin in item.legacy_origins:
                self._catalogs.pop(origin)
            return WorkspaceResultV1(())
        try:
            if action == "rename-workspace":
                assert request.name is not None
                await settled_io(self.registry.rename_workspace, workspace_id, request.name)
            elif action == "add-path":
                assert request.alias is not None and request.path is not None
                await settled_io(self.registry.add_path, workspace_id, request.alias, request.path)
            elif action == "update-path":
                assert request.path_id is not None and request.alias is not None and request.path is not None
                await settled_io(self.registry.update_path, workspace_id, request.path_id, request.alias, request.path)
            elif action == "remove-path":
                assert request.path_id is not None
                await settled_io(self.registry.remove_path, workspace_id, request.path_id)
            elif action == "set-default-path":
                await settled_io(self.registry.set_default_path, workspace_id, request.path_id)
        except ValueError as error:
            raise _workspace_edit_error(error) from error
        return WorkspaceResultV1((await self._logical_info(await settled_io(self.registry.workspace, workspace_id)),))

    async def workspace_models(
        self, path: str | None, model_id: str | None = None, *,
        workspace_id: str | None = None,
    ) -> SessionModelsV1:
        """Preview models using the current admitted workspace path."""
        from loushang.apphost.integrations.session_control import (
            project_workspace_models,
        )

        if self._closed:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        workspace = await self._select_workspace_for_read(path) if path is not None else None
        if workspace_id is not None:
            link = await self._available_default_path(await self._workspace_by_id(workspace_id))
            if link is not None:
                workspace = link.path
        active, choices, default_level = await settled_io(
            self._preview_workspace_models, workspace, self._model,
        )
        return project_workspace_models(active, choices, default_level, model_id=model_id)

    async def _select_workspace_for_read(self, path: str) -> Path:
        if self._closed:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        try:
            return await settled_io(self.registry.select, path)
        except (OSError, ValueError):
            raise AppServiceError(AppErrorCodeV1.NOT_FOUND) from None

    async def _registered_workspace_for_read(self, path: str) -> tuple[Path, WorkspaceCatalogT]:
        root = await self._select_workspace_for_read(path)
        catalog = self._catalogs.get(root)
        if catalog is None:
            raise AppServiceError(AppErrorCodeV1.NOT_FOUND)
        return root, catalog

    async def _preview_workspace(self, path: str, request: WorkspacePreviewRequestV1) -> WorkspaceResultV1:
        root, catalog = await self._registered_workspace_for_read(path)
        if root != Path(path):
            raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)
        return await self._read_workspace_preview(root, catalog, request)

    async def _read_workspace_preview(
        self, root: Path, catalog: WorkspaceCatalogT, request: WorkspacePreviewRequestV1,
    ) -> WorkspaceResultV1:
        scope = catalog.scopes[0]
        if scope.fingerprint != request.scope_fingerprint:
            raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)
        try:
            opened = await settled_io(self.registry.preview, root, request.reference, request.base)
        except WorkspacePreviewError as exc:
            raise AppServiceError(AppErrorCodeV1(exc.code)) from None
        preview: WorkspacePreviewV1
        if isinstance(opened, WorkspaceFileRead):
            preview = WorkspaceFilePreviewV1(opened.path, opened.text)
        else:
            entries = tuple(WorkspacePreviewEntryV1(name, kind) for name, kind in opened.entries)
            preview = WorkspaceDirectoryPreviewV1(opened.path, entries, opened.limited)
        return WorkspaceResultV1((_workspace_info(root, scope, preview=preview),))

    async def _inspect_workspace_result(
        self, path: Path, catalog: WorkspaceCatalogT, session_id: str | None
    ) -> WorkspaceResultV1:
        scope = catalog.scopes[0]
        report = await self._inspect_workspace(path, catalog, scope, session_id)
        return WorkspaceResultV1((_workspace_info(path, scope, inspection=report),))

    async def workspace(self, request: WorkspaceRequestV1) -> WorkspaceResultV1:
        if request.action == "allocate-temporary":
            # Old callers still receive a creation scope, backed by the same
            # default Workspace as every other ordinary chat.
            item = await settled_io(self.registry.default_workspace)
            scope = (await self._logical_catalog(item)).scopes[0]
            return WorkspaceResultV1((_workspace_info(scope.cwd, scope),))
        if request.action in request.logical_actions:
            if self._closed:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            return await self._logical_workspace(request)
        if request.preview is not None and request.path is not None:
            return await self._preview_workspace(request.path, request.preview)
        if request.action == "inspect":
            path, catalog = await self._registered_workspace_for_read(cast(str, request.path))
            if self.registry.is_temporary(path):
                raise AppServiceError(AppErrorCodeV1.NOT_FOUND)
            return await self._inspect_workspace_result(path, catalog, request.session_id)

        if request.action == "open" and request.path is not None:
            selected = await settled_io(self.registry.select, request.path)
            matches = [
                item for item in await settled_io(self.registry.workspaces)
                if any(link.path == selected for link in item.paths)
            ]
            if len(matches) > 1:
                raise AppServiceError(AppErrorCodeV1.REVISION_CONFLICT)
            if matches and selected not in matches[0].legacy_origins:
                return WorkspaceResultV1((await self._logical_info(matches[0]),))
            scope = self._add(selected).scopes[0]
            return WorkspaceResultV1((_workspace_info(selected, scope),))
        if request.action == "unregister" and request.path is not None:
            registered = self._catalogs.get(Path(request.path))
            if registered is not None and any(
                self._retained_transcript_root(scope.session_dir) for scope in registered.scopes
            ):
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        entries = await self._workspace_entries(request)
        return WorkspaceResultV1(
            tuple(
                _workspace_info(path, catalog.scopes[0])
                for path, catalog in entries
                if catalog.scopes[0].workspace_id is None
            )
        )

    async def delete_session_history(self, identity: SessionIdentityV1) -> None:
        catalog = self._find(lambda scope: scope.fingerprint == identity.scope_fingerprint)
        await catalog.delete_session_history(identity)

    async def _workspace_entries(self, request):
        if request.action == "register":
            await self.register(request.path)
        elif request.action == "create":
            path = await self._create_workspace(request.path)
            return ((path, self._add(path)),)
        elif request.action == "unregister":
            path = Path(request.path)
            catalog = self._catalogs.get(path)
            if catalog is not None:
                await catalog.close()
            await asyncio.to_thread(self.registry.unregister, request.path)
            self._catalogs.pop(path, None)
        entries = self._catalogs.items()
        if request.action == "projects":
            entries = (
                (root, catalog)
                for root, catalog in entries
                if not self.registry.is_temporary(root)
            )
        return entries

    @property
    def scopes(self):
        return tuple(catalog.scopes[0] for catalog in self._catalogs.values())

    @property
    def pending_sessions(self):
        return tuple(
            session
            for catalog in self._catalogs.values()
            for session in catalog.pending_sessions
        )

    def _add(self, path: Path) -> WorkspaceCatalogT:
        if self._closed:
            raise ValueError("workspace_catalog_closed")
        if path not in self._catalogs:
            self._catalogs[path] = self._create_catalog(path)
        return self._catalogs[path]

    async def _create_workspace(self, value: str) -> Path:
        try:
            return await asyncio.to_thread(self.registry.create, value)
        except WorkspaceRegistrationError as exc:
            raise AppServiceError(AppErrorCodeV1.WORKSPACE_REGISTRATION_FAILED) from exc
        except ValueError as exc:
            raise AppServiceError(AppErrorCodeV1.INVALID_REQUEST) from exc
        except OSError as exc:
            code = _WORKSPACE_CREATE_ERRORS.get(exc.errno, AppErrorCodeV1.OPERATION_UNAVAILABLE)
            raise AppServiceError(code) from exc

    async def register(self, value: str) -> Path:
        path = await asyncio.to_thread(self.registry.register, value)
        self._add(path)
        return path

    async def select(self, value: str):
        path = await asyncio.to_thread(self.registry.select, value)
        return self._add(path).scopes[0]

    def _for_create(self, request):
        return self._find(lambda scope: scope.fingerprint == request.creator_scope_id)

    def _for_reference(self, reference):
        return self._find(lambda scope: scope.source_id == reference.source_id)

    def _find(self, matches):
        if not self._closed:
            for catalog in self._catalogs.values():
                if any(matches(scope) for scope in catalog.scopes):
                    return catalog
        raise ValueError("workspace_not_registered")

    async def discover_sessions(self, scope, *, stop):
        catalog = self._find(
            lambda item: (
                item.scope is scope.scope
                and item.fingerprint == scope.scope_fingerprint
            )
        )
        return await catalog.discover_sessions(scope, stop=stop)

    async def workspace_identities(self, fingerprint, scope, *, limit):
        catalog = self._find(
            lambda item: (
                item.fingerprint == fingerprint and item.discovery_scope is scope
            )
        )
        return await catalog.list_identities((scope,), limit=limit)

    async def list_identities(self, scopes, *, limit):
        result = []
        for catalog in self._catalogs.values():
            result.extend(await catalog.list_identities(scopes, limit=limit))
            if len(result) > limit:
                raise ValueError("session_catalog_limit")
        return tuple(result)

    async def open_candidate(self, reference):
        catalog = self._for_reference(reference)
        return await self._open_workspace_candidate(catalog, reference)

    async def find_created_candidate(self, request):
        return await self._for_create(request).find_created_candidate(request)

    async def create_candidate(self, intent):
        return await self._for_create(intent.request).create_candidate(intent)

    def fence(self) -> None:
        self._closed = True
        for catalog in self._catalogs.values():
            catalog.fence()

    async def close(self) -> None:
        self.fence()
        results = await asyncio.gather(
            *(c.close() for c in self._catalogs.values()), return_exceptions=True
        )
        failures = [result for result in results if isinstance(result, BaseException)]
        if failures:
            raise BaseExceptionGroup("workspace_cleanup_incomplete", failures)
        await asyncio.to_thread(self.registry.close)


def _workspace_info(
    path: Path,
    scope: CanonicalTranscriptScope,
    *,
    inspection: dict[str, object] | None = None,
    preview: WorkspacePreviewV1 | None = None,
) -> WorkspaceInfoV1:
    return WorkspaceInfoV1(str(path), scope.scope, scope.fingerprint, inspection, preview)
