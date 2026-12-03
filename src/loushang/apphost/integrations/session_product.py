"""Private Product Session bindings for AppHost.

AppHost adopts the foreground Session returned by a Product factory. A Product
with no transcript storage can supply one static Session identity instead.
"""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from secrets import token_hex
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
from loushang.apphost.catalog import _InstalledAdmissionSource
from loushang.apphost.contracts import (
    AdmissionIdentityV1,
    AppHostAdmissionSubjectKind,
    AppHostSessionLeaseV1,
    OpenedProductCandidateV1,
    ProductProfileBindingV1,
    ProfileRegistrationV1,
    ScopedProductRuntimeV1,
    SessionBindingKeyV1,
    SessionCandidateMode,
    SessionCandidateRefV1,
    SessionCreateIntentV1,
    SessionCreateRequestV1,
    SessionDiscoveryScope,
    SessionIdentityEnvelopeV1,
    SessionIdentityProjectionV1,
    _session_binding_key,
)
from loushang.apphost.runtime import _BoundProfileView
from loushang.foundation._owned_tasks import _try_settle_owned_closes
from loushang.harness.runtime import await_owned_task
from loushang.harness.runtime._owned_tasks import (
    _get_close_task,
    _UnpublishedProductOwners,
)
from loushang.harness.worker._product_attempt_lifecycle import (
    _BoundProductWorkerAttempt,
    _JoinedWorkerStatus,
    _ProductWorkerRuntimeJoin,
    _require_worker_join_receipt,
    _require_worker_join_status,
)
from loushang.harness.worker.product_activation import ProductWorkerActivationReceiptV1

from .session_control import (
    _EventProjection,
    _HostedBinding,
    _LeasedForegroundBindingMethods,
    _SnapshotProjection,
    _validate_foreground_binding,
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
    compose: Callable[
        [str, _StaticSessionCatalog, _InstalledAdmissionSource, ProfileRegistrationV1],
        Awaitable[_ExplicitProductAppHostLifecycle[_ProbeLatchT, _ProbeCloseReportT]],
    ],
    *,
    product_id: str,
    compatibility_id: str,
    provider_id: str,
    locator_revision: str,
    generation_prefix: str,
    profile_id: str,
    profile_version: str,
    candidate_error: Callable[[str], Exception],
    binding_type: type[_ProbeBindingT],
    invalid_binding: Callable[[], RuntimeError],
    complete: Callable[[_ProbeBindingT], _ProbeResultT],
    failed: Callable[[BaseException, bool], _ProbeResultT],
    cleanup_failure: Callable[[], RuntimeError],
) -> _ProbeResultT:
    """Own one static resume candidate through profile attachment and settlement."""

    composition: _ExplicitProductAppHostLifecycle[_ProbeLatchT, _ProbeCloseReportT] | None = None
    lease: AppHostSessionLeaseV1 | None = None
    try:
        session_id = token_hex(16)
        generation_id = f"{generation_prefix}{token_hex(16)}"
        envelope = SessionIdentityEnvelopeV1(
            product_id=product_id,
            product_compatibility_id=compatibility_id,
            continuity_id=f"continuity-{session_id}",
            session_id=session_id,
            provider_id=provider_id,
            locator_token=token_hex(16),
        )
        reference = SessionCandidateRefV1(provider_id, session_id, locator_revision)
        sessions = _StaticSessionCatalog(
            SessionIdentityProjectionV1(
                reference=reference,
                scope=SessionDiscoveryScope.USER_GLOBAL_CANONICAL,
                mode=SessionCandidateMode.CANONICAL,
                envelope=envelope,
            ),
            error=candidate_error,
        )
        product_admission = _InstalledAdmissionSource(
            AdmissionIdentityV1(generation_id, AppHostAdmissionSubjectKind.PRODUCT, product_id)
        )
        profile = ProfileRegistrationV1.for_generation(
            generation_id=generation_id, profile_id=profile_id, profile_version=profile_version,
            factory=_StaticResumeProfileFactory(profile_id),
            admission_source=_InstalledAdmissionSource(
                AdmissionIdentityV1(generation_id, AppHostAdmissionSubjectKind.PROFILE, profile_id)
            ),
        )
        composition = await compose(generation_id, sessions, product_admission, profile)
        lease = await composition.attach_resume(reference=reference, profile_id=profile_id)
        binding = getattr(lease.profile_binding, "opaque_binding", None)
        if type(binding) is not binding_type:
            raise invalid_binding()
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


@dataclass(frozen=True, slots=True)
class _StaticResumeProfileFactory:
    profile_id: str

    async def bind_profile(self, binding: object) -> _BorrowedProfileLease:
        return _BorrowedProfileLease(self.profile_id, binding)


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


class _WorkerActivationBinding(Protocol):
    @property
    def binding_key(self) -> SessionBindingKeyV1: ...


class _HostedWorkerRuntime:
    """Own the joined Worker while exposing its non-owning profile binding."""

    __slots__ = ("_attempt", "_profile")

    def __init__(
        self, attempt: _BoundProductWorkerAttempt[Any], binding: _WorkerActivationBinding
    ) -> None:
        self._attempt = attempt
        self._profile = _ProductBindingView(binding.binding_key, binding)

    @property
    def binding_key(self) -> SessionBindingKeyV1:
        return self._profile.binding_key

    @property
    def profile_binding(self) -> ProductProfileBindingV1:
        return self._profile

    async def close(self) -> None:
        await self._attempt.close()


_HostedWorkerStatusT = TypeVar("_HostedWorkerStatusT", bound=_JoinedWorkerStatus)


class _HostedWorkerProductFactory(_ProductWorkerRuntimeJoin[_HostedWorkerStatusT]):
    """Join Hosted candidate admission to the existing Worker runtime owner."""

    __slots__ = ()

    def _project_status(
        self, key: SessionBindingKeyV1, receipt: ProductWorkerActivationReceiptV1,
        status: _HostedWorkerStatusT,
    ) -> _WorkerActivationBinding:
        raise NotImplementedError

    async def create_runtime(self, candidate: OpenedProductCandidateV1) -> ScopedProductRuntimeV1:
        failure = self._join_attempt_type._failure

        def bind_status(
            key: SessionBindingKeyV1, receipt: ProductWorkerActivationReceiptV1,
            status: _HostedWorkerStatusT,
        ) -> _WorkerActivationBinding:
            _require_worker_join_status(receipt, status, failure=failure)
            return self._project_status(key, receipt, status)

        return await self._create_worker_runtime(
            read_candidate=lambda: _read_product_binding(
                candidate, invalid=lambda: failure("candidate_invalid"),
            ),
            require_receipt=lambda receipt, key: _require_worker_join_receipt(
                receipt, key, failure=failure,
            ),
            bind_status=bind_status,
            runtime_type=_HostedWorkerRuntime,
        )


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
