"""Private Product Session bindings for AppHost.

AppHost adopts the foreground Session returned by a Product factory. A Product
with no transcript storage can supply one static Session identity instead.
"""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import replace
from typing import Any, Generic, Protocol, TypeVar, cast

from loushang.apphost._ownership import (
    _ClaimedCandidateView,
    _CompletionReport,
    _ExplicitProductAppHostLifecycle,
    _method_descriptor,
    _OpenedCandidateView,
    _ProductBindingView,
    _read_product_binding,
    _settle_owned_closes,
)
from loushang.apphost.contracts import (
    AppHostSessionLeaseV1,
    OpenedProductCandidateV1,
    ProductProfileBindingV1,
    ScopedProductRuntimeV1,
    SessionBindingKeyV1,
    SessionCandidateRefV1,
    SessionCreateIntentV1,
    SessionCreateRequestV1,
    SessionDiscoveryScope,
    SessionIdentityCatalogPortV1,
    SessionIdentityEnvelopeV1,
    SessionIdentityProjectionV1,
    _session_binding_key,
)
from loushang.apphost.runtime import AppHostRuntimeV1, _BoundProfileView
from loushang.appserver.protocol import SessionIdentityV1, SessionOpenSpecV1
from loushang.appservice.discovery_ports import HostedSessionDiscoveryScopeV1
from loushang.appservice.ports import (
    HostedSessionResolutionErrorV1,
    HostedSessionResolutionFailureV1,
)
from loushang.foundation._owned_tasks import _try_settle_owned_closes
from loushang.harness.events import RuntimeEvent
from loushang.harness.runtime import await_owned_task
from loushang.harness.runtime._owned_tasks import (
    _get_close_task,
    _UnpublishedProductOwners,
)
from loushang.harness.session import SessionControlPort

from ._canonical_transcript_catalog import (
    canonical_discovery_scope,
    session_identity_matches_open,
)
from .session_control import (
    EventT,
    SnapshotT,
    _EventProjection,
    _HostedBinding,
    _SnapshotProjection,
    _validate_foreground_binding,
    canonical_resume_reference,
)

BindingT = TypeVar(
    "BindingT", bound=_HostedBinding[_SnapshotProjection, _EventProjection]
)
BindingCo = TypeVar(
    "BindingCo",
    bound=_HostedBinding[_SnapshotProjection, _EventProjection],
    covariant=True,
)


class _SessionFactory(Protocol[BindingCo]):
    async def create_session(
        self, *, binding_key: SessionBindingKeyV1, opaque_session_binding: object
    ) -> BindingCo: ...


class _SessionCatalogOwner(Protocol):
    def fence(self) -> None: ...
    async def close(self) -> None: ...


_ProbeBindingT = TypeVar("_ProbeBindingT")
_ProbeLatchT = TypeVar("_ProbeLatchT")
_ProbeCloseReportT = TypeVar("_ProbeCloseReportT", bound=_CompletionReport)
_ProbeResultT = TypeVar("_ProbeResultT")


async def _run_ephemeral_resume(
    open_candidate: Callable[
        [],
        Awaitable[tuple[_ExplicitProductAppHostLifecycle[_ProbeLatchT, _ProbeCloseReportT], SessionCandidateRefV1]],
    ],
    *,
    profile_id: str,
    read_binding: Callable[[object], _ProbeBindingT],
    complete: Callable[[_ProbeBindingT], _ProbeResultT],
    failed: Callable[[BaseException, bool], _ProbeResultT],
    cleanup_failure: Callable[[], RuntimeError],
) -> _ProbeResultT:
    """Attach temporarily and settle the lease, Session and composition in order."""

    composition: _ExplicitProductAppHostLifecycle[_ProbeLatchT, _ProbeCloseReportT] | None = None
    lease: AppHostSessionLeaseV1 | None = None
    try:
        composition, reference = await open_candidate()
        lease = await composition.attach_resume(reference=reference, profile_id=profile_id)
        binding = read_binding(lease.profile_binding)
        key = lease.binding_key
        await lease.close()
        lease = None
        await composition.close_session(key)
        await composition.close()
        composition = None
        return complete(binding)
    except BaseException as error:
        closes = (
            None if lease is None else lease.close,
            None if composition is None else composition.close,
        )
        if isinstance(error, asyncio.CancelledError):
            await _settle_owned_closes(
                *closes, failure=cleanup_failure(), join_owned=await_owned_task,
            )
            raise
        return failed(error, await _try_settle_owned_closes(*closes))


class _BorrowedProfileLease:
    """Detach a profile view while its runtime retains Session ownership."""

    __slots__ = ("_binding", "_closed", "_profile_id")

    def __init__(self, profile_id: str, binding: object) -> None:
        self._profile_id = profile_id
        self._binding = binding
        self._closed = False

    @classmethod
    def from_foreground(
        cls,
        profile_id: str,
        runtime: ProductProfileBindingV1,
        *,
        label: str,
        invalid: Callable[[], RuntimeError],
        execution_claimed: Callable[[object], bool],
    ) -> _BorrowedProfileLease:
        key, binding = _read_product_binding(runtime, invalid=invalid)
        _validate_foreground_binding(binding, key, label=label)
        if execution_claimed(binding):
            raise RuntimeError(f"{label} Session already has an execution owner")
        return cls(profile_id, binding)

    @property
    def profile_id(self) -> str:
        return self._profile_id

    @property
    def profile_binding(self) -> object:
        return self._binding

    async def close(self) -> None:
        self._closed = True


class _StaticClaimedCandidate(_ClaimedCandidateView[object]):
    __slots__ = ()

    def __init__(self, reference: SessionCandidateRefV1) -> None:
        super().__init__(reference, None)

    @property
    def opaque_binding(self) -> object:
        return self

    async def close(self) -> None:
        return None


class _StaticOpenedCandidate(_OpenedCandidateView[object]):
    __slots__ = ()

    def __init__(self, envelope: SessionIdentityEnvelopeV1) -> None:
        super().__init__(_session_binding_key(envelope), None)

    @property
    def opaque_binding(self) -> object:
        return self

    async def close(self) -> None:
        return None


class _StaticSessionCatalog:
    """Expose one preselected identity for a Product without transcript storage."""

    __slots__ = ("_projection", "_error")

    def __init__(
        self,
        projection: SessionIdentityProjectionV1,
        *,
        error: Callable[[str], Exception],
    ) -> None:
        self._projection = projection
        self._error = error

    @property
    def projection(self) -> SessionIdentityProjectionV1:
        return self._projection

    async def list_identities(
        self, scopes: tuple[SessionDiscoveryScope, ...], *, limit: int
    ) -> tuple[SessionIdentityProjectionV1, ...]:
        if self._projection.scope not in scopes or limit < 1:
            return ()
        return (self._projection,)

    async def open_candidate(
        self, reference: SessionCandidateRefV1
    ) -> _StaticSessionCatalog:
        if reference != self._projection.reference:
            raise self._error("candidate_stale")
        return self

    async def find_created_candidate(
        self, request: SessionCreateRequestV1
    ) -> _StaticSessionCatalog | None:
        return None

    async def create_candidate(
        self, intent: SessionCreateIntentV1
    ) -> _StaticSessionCatalog:
        raise self._error("create_forbidden")

    async def verify_current(self) -> None:
        return None

    async def claim(self) -> _StaticClaimedCandidate:
        return _StaticClaimedCandidate(self._projection.reference)

    async def close(self) -> None:
        return None

    async def open_product_candidate(
        self, candidate: object, envelope: SessionIdentityEnvelopeV1
    ) -> _StaticOpenedCandidate:
        claimed = getattr(candidate, "opaque_binding", None)
        selected = self._projection.envelope
        if (
            not isinstance(claimed, _StaticClaimedCandidate)
            or selected is None
            or envelope.product_id != selected.product_id
            or envelope.product_compatibility_id != selected.product_compatibility_id
            or claimed.reference.candidate_id != envelope.session_id
        ):
            raise self._error("candidate_rejected")
        return _StaticOpenedCandidate(envelope)


class _LeasedForegroundBindingMethods(Generic[SnapshotT, EventT]):
    """Own the profile lease and the exact Session that it was issued for."""

    __slots__ = (
        "_binding", "_close_lock", "_close_task", "_identity", "_lease",
        "_lease_closed", "_runtime", "_runtime_closed", "_execution_projection",
    )

    _binding: _HostedBinding[SnapshotT, EventT]
    _close_lock: asyncio.Lock
    _close_task: asyncio.Task[None] | None
    _identity: SessionIdentityV1 | None
    _lease: AppHostSessionLeaseV1
    _lease_closed: bool
    _runtime: AppHostRuntimeV1
    _runtime_closed: bool
    _execution_projection: tuple[object, ...] | None

    def __init__(
        self,
        *,
        runtime: AppHostRuntimeV1,
        lease: AppHostSessionLeaseV1,
        binding: _HostedBinding[SnapshotT, EventT],
        identity: SessionIdentityV1 | None = None,
    ) -> None:
        self._runtime = runtime
        self._lease = lease
        self._binding = binding
        self._identity = identity
        self._lease_closed = False
        self._runtime_closed = False
        self._close_lock = asyncio.Lock()
        self._close_task = None
        self._execution_projection = None

    @property
    def identity(self) -> SessionIdentityV1:
        return self._binding.identity if self._identity is None else self._identity

    @property
    def control(self) -> SessionControlPort | None:
        return self._binding.control

    def project_snapshot(self) -> SnapshotT:
        return self._binding.project_snapshot()

    def project_explicit_title(self) -> str | None:
        getter = getattr(self._binding, "project_explicit_title", None)
        return getter() if callable(getter) else None

    def project_title(self) -> str:
        getter = getattr(self._binding, "project_title", None)
        return getter() if callable(getter) else self._binding.project_snapshot().title

    def project_event(self, event: RuntimeEvent[object]) -> EventT | None:
        return self._binding.project_event(event)

    async def respond_interaction(self, interaction_id: str, outcome: str) -> bool:
        return await self._binding.respond_interaction(interaction_id, outcome)

    def _seal_execution_projection(
        self,
        request: SessionOpenSpecV1,
        *,
        original: SessionIdentityV1,
        runtime: AppHostRuntimeV1,
        profile_id: str,
        admits: Callable[[SessionOpenSpecV1], bool],
    ) -> None:
        """Bind the admitted scope to this exact runtime, lease, and control."""
        if (
            self._runtime is not runtime
            or self._lease.profile_id != profile_id
            or self._lease.profile_binding is not self._binding
            or self._lease.binding_key != _session_binding_key(original)
            or not admits(request)
            or self.identity != _foreground_selection_identity(original, request)
            or not session_identity_matches_open(request, self.identity)
            or self._execution_projection is not None
            or self._close_task is not None
        ):
            raise ValueError("invalid managed execution projection")
        self._execution_projection = (
            self._binding, self._lease, self._runtime, original, self.identity,
            self.control, self._lease.profile_id, self,
        )

    async def close(self) -> None:
        async with self._close_lock:
            if self._runtime_closed:
                return
            task = self._close_task = _get_close_task(
                self._close_task, self._close_once
            )
        await await_owned_task(task)

    async def _close_once(self) -> None:
        if not self._lease_closed:
            await self._lease.close()
            self._lease_closed = True
        if not self._runtime_closed:
            await self._runtime.close_session(self._lease.binding_key)
            self._runtime_closed = True


def _owns_execution_projection(
    owner: _LeasedForegroundBindingMethods[Any, Any], binding: object,
) -> bool:
    """Check that the same admitted lease still owns the projected control."""
    proof = owner._execution_projection
    return bool(
        proof is not None and proof[7] is owner and binding is owner._binding is proof[0]
        and owner._lease is proof[1] and owner._runtime is proof[2]
        and owner._binding.identity == proof[3] and owner.identity == proof[4]
        and owner.control is proof[5]
        and owner._lease.profile_binding is binding
        and owner._lease.profile_id == proof[6]
        and owner._lease.binding_key == SessionBindingKeyV1(
            owner.identity.product_id, owner.identity.continuity_id, owner.identity.session_id
        )
        and owner._close_task is None
    )


def _foreground_selection_identity(
    original: SessionIdentityV1, request: SessionOpenSpecV1,
) -> SessionIdentityV1:
    """Keep the canonical Session identity and project only the admitted scope."""
    return replace(original, scope=request.scope, scope_fingerprint=request.scope_fingerprint)


LeasedBindingT = TypeVar(
    "LeasedBindingT", bound=_LeasedForegroundBindingMethods[Any, Any]
)


class _ForegroundWorkspaceCatalog(Protocol):
    def admits(self, scope: HostedSessionDiscoveryScopeV1) -> bool: ...

    async def workspace_identities(
        self, fingerprint: str, scope: SessionDiscoveryScope, *, limit: int
    ) -> tuple[SessionIdentityProjectionV1, ...]: ...


class _ForegroundSessionResolver(Generic[LeasedBindingT]):
    """Admit, attach and publish a foreground binding under one AppHost owner."""

    __slots__ = (
        "_runtime", "_sessions", "_profile_id", "_operation_id", "_scopes",
        "_managed_selection", "_open_consumed",
    )

    _product_id: str
    _product_label: str
    _candidate_limit: int
    _cleanup_error: str
    _lease_owner_type: type[LeasedBindingT]

    def __init__(
        self,
        *,
        runtime: AppHostRuntimeV1,
        sessions: SessionIdentityCatalogPortV1,
        profile_id: str,
        operation_id_factory: Callable[[], str],
        admitted_scopes: tuple[HostedSessionDiscoveryScopeV1, ...] | None,
        managed_selection: bool,
    ) -> None:
        self._runtime = runtime
        self._sessions = sessions
        self._profile_id = profile_id
        self._operation_id = operation_id_factory
        self._scopes = admitted_scopes
        self._managed_selection = managed_selection
        self._open_consumed = False

    def _workspace_catalog(self) -> _ForegroundWorkspaceCatalog | None:
        return None

    @staticmethod
    def _execution_claimed(binding: object) -> bool:
        raise NotImplementedError

    def _exclusive_open(self) -> bool:
        return False

    def admits(self, request: SessionOpenSpecV1) -> bool:
        scope = HostedSessionDiscoveryScopeV1(
            request.product_id, request.scope, request.scope_fingerprint,
        )
        workspace_catalog = self._workspace_catalog()
        if workspace_catalog is not None:
            return workspace_catalog.admits(scope)
        return self._scopes is None or scope in self._scopes

    def _seal_managed_execution(
        self,
        owner: LeasedBindingT,
        request: SessionOpenSpecV1,
        *,
        resolver_type: type[_ForegroundSessionResolver[LeasedBindingT]],
        execution: bool,
    ) -> None:
        if type(owner) is not self._lease_owner_type:
            raise ValueError("invalid managed execution owner")
        original = owner._binding.identity
        if type(self) is not resolver_type or not self._managed_selection or not execution:
            raise ValueError("invalid managed execution projection")
        owner._seal_execution_projection(
            request, original=original, runtime=self._runtime,
            profile_id=self._profile_id, admits=self.admits,
        )

    @asynccontextmanager
    async def _open_binding(
        self, request: SessionOpenSpecV1
    ) -> AsyncIterator[LeasedBindingT]:
        if type(request) is not SessionOpenSpecV1 or request.product_id != self._product_id:
            raise ValueError(f"{self._product_label} hosted open request is invalid")
        if not self.admits(request):
            raise HostedSessionResolutionErrorV1(HostedSessionResolutionFailureV1.UNAVAILABLE)
        if self._exclusive_open():
            if request.session_id is not None or self._open_consumed:
                raise HostedSessionResolutionErrorV1(HostedSessionResolutionFailureV1.UNAVAILABLE)
            self._open_consumed = True
        workspace_catalog = self._workspace_catalog()
        try:
            if request.session_id is None:
                operation_id = self._operation_id()
                lease = await self._runtime.attach_create(
                    SessionCreateRequestV1(
                        product_id=request.product_id,
                        creator_scope_id=request.scope_fingerprint,
                        operation_id=operation_id,
                        requested_continuity_id=request.continuity_id,
                        requested_scope=canonical_discovery_scope(request.scope),
                    ),
                    profile_id=self._profile_id,
                )
            else:
                scope = canonical_discovery_scope(request.scope)
                if workspace_catalog is None:
                    projections = await self._sessions.list_identities((scope,), limit=self._candidate_limit)
                else:
                    projections = await workspace_catalog.workspace_identities(
                        request.scope_fingerprint, scope, limit=self._candidate_limit,
                    )
                reference = canonical_resume_reference(
                    request,
                    projections,
                    scope=scope,
                    limit=self._candidate_limit,
                    missing_is_authoritative=self._scopes is not None,
                    label=self._product_label,
                )
                lease = await self._runtime.attach_resume(
                    product_id=request.product_id, reference=reference, profile_id=self._profile_id,
                )
        except BaseException:
            self._open_consumed = False
            raise
        if self._execution_claimed(lease.profile_binding):
            # The original execution owner retains the Session.
            await lease.close()
            raise ValueError(f"{self._product_label} Session already has an execution owner")
        owner: LeasedBindingT | None = None
        try:
            binding = lease.profile_binding
            _validate_foreground_binding(binding, lease.binding_key, label=self._product_label)
            binding = cast(_HostedBinding[Any, Any], binding)
            original = binding.identity
            identity = None
            if self._managed_selection:
                if (
                    original.product_id != request.product_id
                    or original.continuity_id != request.continuity_id
                    or (
                        request.session_id is not None
                        and original.session_id != request.session_id
                    )
                ):
                    raise ValueError("managed canonical identity mismatch")
                identity = _foreground_selection_identity(original, request)
            owner = self._lease_owner_type(
                runtime=self._runtime, lease=lease, binding=binding, identity=identity
            )
            if not session_identity_matches_open(request, owner.identity):
                raise ValueError(f"{self._product_label} hosted binding identity mismatch")
            yield owner
        except BaseException:
            if owner is None:
                await _settle_owned_closes(
                    lambda: lease.close(),
                    lambda: self._runtime.close_session(lease.binding_key),
                    failure=RuntimeError(self._cleanup_error),
                    join_owned=await_owned_task,
                )
            else:
                await owner.close()
            self._open_consumed = False
            raise


class _ForegroundSessionOwner(_ProductBindingView[object], Generic[BindingT]):
    """Adopt one Product Session before inspecting its public surface."""

    __slots__ = (
        "_profile",
        "_close_lock",
        "_close_task",
        "_closed",
    )

    def __init__(
        self, binding: object, key: SessionBindingKeyV1, *, label: str
    ) -> None:
        close = getattr(binding, "close", None)
        if not inspect.iscoroutinefunction(close):
            raise TypeError(f"{label} foreground Session has no close owner")
        super().__init__(key, binding)
        self._close_lock = asyncio.Lock()
        self._close_task: asyncio.Task[None] | None = None
        self._closed = False

    @property
    def binding(self) -> BindingT:
        return cast(BindingT, self._binding)

    async def close(self) -> None:
        async with self._close_lock:
            if self._closed:
                return
            task = self._close_task = _get_close_task(
                self._close_task, lambda: self.binding.close()
            )
        await await_owned_task(task)
        async with self._close_lock:
            if self._close_task is task:
                self._closed = True
                self._close_task = None

    @property
    def profile_binding(self) -> ProductProfileBindingV1:
        return self._profile

    def _publish(self) -> None:
        self._profile = _BoundProfileView(self, self._binding_key)


class _ForegroundProductFactory(Generic[BindingT]):
    """Create foreground Product Sessions without a Hosting/Worker owner."""

    _product_id: str
    _product_label: str

    __slots__ = (
        "_create_session",
        "_unpublished",
        "_session_factory",
        "_session_owner",
    )

    def __init__(
        self,
        factory: _SessionFactory[BindingT],
        *,
        session_owner: _SessionCatalogOwner | None = None,
    ) -> None:
        if not inspect.iscoroutinefunction(
            _method_descriptor(factory, "create_session")
        ):
            raise TypeError(
                f"{self._product_label} hosted application create_session port is invalid"
            )
        self._create_session = factory.create_session
        self._session_factory = factory
        self._unpublished = _UnpublishedProductOwners[_ForegroundSessionOwner[BindingT]]()
        self._session_owner = session_owner

    async def create_runtime(
        self,
        candidate: OpenedProductCandidateV1,
    ) -> ScopedProductRuntimeV1:
        await self.settle_pending_cleanup()
        key, opaque = _read_product_binding(
            candidate,
            invalid=lambda: RuntimeError(f"{self._product_id}_foreground_candidate_invalid"),
        )
        if key.product_id != self._product_id:
            raise RuntimeError(f"{self._product_id}_foreground_candidate_invalid")
        raw = await self._create_session(
            binding_key=key,
            opaque_session_binding=opaque,
        )
        try:
            owner: _ForegroundSessionOwner[BindingT] = _ForegroundSessionOwner(
                raw, key, label=self._product_label
            )
        except BaseException:
            raise RuntimeError(
                f"{self._product_id}_foreground_session_unowned"
            ) from None
        self._unpublished.adopt(owner)
        try:
            _validate_foreground_binding(owner.binding, key, label=self._product_label)
        except BaseException:
            await self._unpublished.abort(
                owner, failure=RuntimeError(f"{self._product_id}_foreground_cleanup_incomplete")
            )
            raise RuntimeError(
                f"{self._product_id}_foreground_session_invalid"
            ) from None
        self._unpublished.publish(owner)
        owner._publish()
        return owner

    async def settle_pending_cleanup(self) -> None:
        if not await self._unpublished.retry_cleanup() or self._unpublished.active:
            raise RuntimeError(f"{self._product_id}_foreground_cleanup_incomplete")

    async def close(self) -> None:
        failures: list[Exception] = []
        if self._session_owner is not None:
            try:
                self._session_owner.fence()
            except Exception as error:
                failures.append(error)
        try:
            await self.settle_pending_cleanup()
        except Exception as error:
            failures.append(error)
        if self._session_owner is not None:
            try:
                await self._session_owner.close()
            except Exception as error:
                failures.append(error)
        close_factory = getattr(self._session_factory, "close", None)
        if inspect.iscoroutinefunction(close_factory):
            try:
                await close_factory()
            except Exception as error:
                failures.append(error)
        if failures:
            raise failures[0]

__all__: list[str] = []
