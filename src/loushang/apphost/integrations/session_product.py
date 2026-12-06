"""Private Product Session bindings for AppHost.

AppHost adopts the foreground Session returned by a Product factory. A Product
with no transcript storage can supply one static Session identity instead.
"""

from __future__ import annotations

import asyncio
import inspect
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from secrets import token_hex
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generic,
    Literal,
    Protocol,
    TypeVar,
    cast,
)

from loushang.apphost._ownership import (
    _ClaimedCandidateView,
    _CompletionReport,
    _ExplicitProductAppHostLifecycle,
    _method_descriptor,
    _OpenedCandidateView,
    _ProductBindingView,
    _ProductRollbackControl,
    _read_product_binding,
    _settle_owned_closes,
)
from loushang.apphost.catalog import _InstalledAdmissionSource
from loushang.apphost.contracts import (
    _STABLE_ID,
    AdmissionIdentityV1,
    AppHostAdmissionSubjectKind,
    AppHostSessionLeaseV1,
    OpenedProductCandidateV1,
    ProductProfileBindingV1,
    ProfileLeaseV1,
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
    ProcessHostFactory,
    _BoundProductWorkerAttempt,
    _JoinedWorkerStatus,
    _NativeWorkerProbeAttempt,
    _NativeWorkerProbeRun,
    _ProbeReceiptBinding,
    _ProductWorkerRuntimeJoin,
    _require_worker_join_receipt,
    _require_worker_join_status,
)
from loushang.harness.worker.product_activation import ProductWorkerActivationReceiptV1

from .session_control import (
    _EventProjection,
    _HostedBinding,
    _SnapshotProjection,
    _validate_foreground_binding,
)
from .session_control import _owns_execution_projection as _owns_execution_projection

if TYPE_CHECKING:
    from loushang.harness.journal._private_operations import (
        _PrivateJournalOperations,
        _SelectionSnapshotMethods,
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


AppHostCanaryOperation = Literal["status", "run", "rollback", "enable"]
AppHostCanaryState = Literal["unconfigured", "enabled", "disabled", "ready", "failed"]
_CANARY_STABLE_CODE = re.compile(r"[a-z0-9](?:[a-z0-9._-]{0,127})\Z")
_CANARY_OPAQUE = re.compile(r"\S{1,128}\Z")
_CANARY_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


@dataclass(frozen=True, slots=True)
class _NativeCanaryRequest:
    """Validated input to an explicit, bounded native canary operation."""

    operation: AppHostCanaryOperation
    cwd: Path
    control_path: Path | None
    timeout_seconds: float

    _canary_label: ClassVar[str]

    @staticmethod
    def _default_control_path() -> Path:
        raise NotImplementedError

    def __post_init__(self) -> None:
        if self.operation not in {"status", "run", "rollback", "enable"}:
            raise ValueError(f"{self._canary_label} operation is invalid")
        cwd = Path(self.cwd).expanduser().resolve(strict=False)
        if self.operation == "run" and not cwd.is_dir():
            raise ValueError(f"{self._canary_label} cwd is not a directory")
        control_path = (
            self._default_control_path()
            if self.control_path is None
            else Path(self.control_path).expanduser().absolute()
        )
        if not control_path.is_absolute():
            raise ValueError(f"{self._canary_label} control path must be absolute")
        if (
            isinstance(self.timeout_seconds, bool)
            or not isinstance(self.timeout_seconds, (int, float))
            or not 0.1 <= float(self.timeout_seconds) <= 60.0
        ):
            raise ValueError(f"{self._canary_label} timeout is invalid")
        object.__setattr__(self, "cwd", cwd)
        object.__setattr__(self, "control_path", control_path)
        object.__setattr__(self, "timeout_seconds", float(self.timeout_seconds))


@dataclass(frozen=True, slots=True)
class _NativeCanaryReport:
    """Path-free report from a selected and settled native canary."""

    operation: AppHostCanaryOperation
    state: AppHostCanaryState
    code: str
    selection_generation: int
    receipt_fingerprint: str | None = None
    attempt_fingerprint: str | None = None
    hosting_backend_id: str | None = None
    hosting_transitions: tuple[str, ...] = ()
    report_version: int = 1

    _canary_label: ClassVar[str]
    _maximum_transitions: ClassVar[int]
    _expected_report_version: ClassVar[int]

    def __post_init__(self) -> None:
        if self.operation not in {"status", "run", "rollback", "enable"}:
            raise ValueError(f"{self._canary_label} report operation is invalid")
        if self.state not in {
            "unconfigured",
            "enabled",
            "disabled",
            "ready",
            "failed",
        }:
            raise ValueError(f"{self._canary_label} report state is invalid")
        if _CANARY_STABLE_CODE.fullmatch(self.code) is None:
            raise ValueError(f"{self._canary_label} report code is invalid")
        if type(self.selection_generation) is not int or self.selection_generation < 0:
            raise ValueError(f"{self._canary_label} report generation is invalid")
        for value in (self.receipt_fingerprint, self.attempt_fingerprint):
            if value is not None and _CANARY_SHA256.fullmatch(value) is None:
                raise ValueError(f"{self._canary_label} report fingerprint is invalid")
        if (
            self.hosting_backend_id is not None
            and _CANARY_OPAQUE.fullmatch(self.hosting_backend_id) is None
        ):
            raise ValueError(f"{self._canary_label} backend is invalid")
        if (
            not isinstance(self.hosting_transitions, tuple)
            or len(self.hosting_transitions) > self._maximum_transitions
            or any(
                _CANARY_STABLE_CODE.fullmatch(item) is None
                for item in self.hosting_transitions
            )
        ):
            raise ValueError(f"{self._canary_label} transitions are invalid")
        if (
            type(self.report_version) is not int
            or self.report_version != self._expected_report_version
        ):
            raise ValueError(f"{self._canary_label} report is unsupported")

    @property
    def succeeded(self) -> bool:
        return self.state != "failed"

    def to_dict(self) -> dict[str, object]:
        return {
            "attemptFingerprint": self.attempt_fingerprint,
            "code": self.code,
            "hostingBackendId": self.hosting_backend_id,
            "hostingTransitions": list(self.hosting_transitions),
            "operation": self.operation,
            "receiptFingerprint": self.receipt_fingerprint,
            "reportVersion": self.report_version,
            "selectionGeneration": self.selection_generation,
            "state": self.state,
        }


_ProbeBindingT = TypeVar("_ProbeBindingT", bound=_ProbeReceiptBinding)
_ProbeLatchT = TypeVar("_ProbeLatchT")
_ProbeCloseReportT = TypeVar("_ProbeCloseReportT", bound=_CompletionReport)
_ProbeResultT = TypeVar("_ProbeResultT")
_CanarySnapshotT = TypeVar("_CanarySnapshotT", bound="_SelectionSnapshotMethods")
_CanaryAttemptT = TypeVar("_CanaryAttemptT", bound=_NativeWorkerProbeAttempt[Any])


@dataclass(frozen=True, slots=True)
class _NativeCanaryRollbackControl(Generic[_ProbeLatchT, _CanarySnapshotT]):
    """Latch the same durable selection journal that admitted the canary."""

    journal: _PrivateJournalOperations[Any, _CanarySnapshotT]
    make_latch: Callable[..., _ProbeLatchT]

    async def latch_future_attempts(self) -> _ProbeLatchT:
        snapshot = self.journal.rollback(operation_id=token_hex(16))
        return self.make_latch(
            selection_generation=snapshot.selection_generation,
            active_attempt_fingerprints=(),
        )


class _NativeCanaryAttempts(_NativeWorkerProbeRun[_CanaryAttemptT, _ProbeResultT]):
    __slots__ = ()

    def create_attempt(
        self, *, binding_key: SessionBindingKeyV1, opaque_session_binding: object,
    ) -> _CanaryAttemptT:
        return self.bind_attempt(
            admit_candidate=lambda: isinstance(opaque_session_binding, _StaticOpenedCandidate),
            session_id=binding_key.session_id,
        )


async def _run_native_canary_selection(
    request: _NativeCanaryRequest,
    *,
    request_type: type[_NativeCanaryRequest],
    open_journal: Callable[[Path], _PrivateJournalOperations[Any, _CanarySnapshotT]],
    report: Callable[..., _ProbeResultT],
    code_prefix: str,
    attempt_type: type[_CanaryAttemptT],
    process_host_factory: ProcessHostFactory,
    max_output_bytes: int,
    max_transitions: int,
    make_rollback_latch: Callable[..., _ProbeLatchT],
    compose: Callable[
        [
            _NativeCanaryAttempts[_CanaryAttemptT, _ProbeResultT], _ProductRollbackControl[_ProbeLatchT], str,
            _StaticSessionCatalog, _InstalledAdmissionSource, ProfileRegistrationV1,
        ],
        Awaitable[_ExplicitProductAppHostLifecycle[_ProbeLatchT, _ProbeCloseReportT]],
    ],
    product_id: str,
    compatibility_id: str,
    provider_id: str,
    generation_prefix: str,
    profile_id: str,
    profile_version: str,
    binding_type: type[_ProbeBindingT],
    error: Callable[[str], RuntimeError],
) -> _ProbeResultT:
    """Run the selected probe under its original control journal and Session owner."""

    if type(request) is not request_type:
        raise TypeError(f"{request_type._canary_label} request is invalid")
    journal = open_journal(cast(Path, request.control_path))

    async def run_admitted(snapshot: _CanarySnapshotT) -> _ProbeResultT:
        attempts = _NativeCanaryAttempts(
            product_id=product_id,
            selection_generation=snapshot.selection_generation,
            cwd=request.cwd,
            timeout_seconds=request.timeout_seconds,
            process_host_factory=process_host_factory,
            attempt_type=attempt_type,
            report=report,
            max_output_bytes=max_output_bytes,
            max_transitions=max_transitions,
        )
        rollback = _NativeCanaryRollbackControl(journal, make_rollback_latch)
        return await _run_ephemeral_resume(
            partial(compose, attempts, rollback),
            product_id=product_id,
            compatibility_id=compatibility_id,
            provider_id=provider_id,
            locator_revision=attempts.locator_revision,
            generation_prefix=generation_prefix,
            profile_id=profile_id,
            profile_version=profile_version,
            candidate_error=lambda reason: error(code_prefix + reason),
            binding_type=binding_type,
            invalid_binding=lambda: error(code_prefix + "binding_invalid"),
            complete=attempts.complete,
            failed=attempts.failed,
            cleanup_failure=attempts.cleanup_failure,
        )

    return await journal.execute_selection_command(
        request.operation,
        timeout_seconds=request.timeout_seconds,
        new_operation_id=lambda: token_hex(16),
        report_selection=lambda operation, snapshot: report(
            operation=operation, state=snapshot.state, code=code_prefix + snapshot.state,
            selection_generation=snapshot.selection_generation,
        ),
        report_failure=lambda operation, code, selection_generation: report(
            operation=operation, state="failed", code=code,
            selection_generation=selection_generation,
        ),
        run_admitted=run_admitted,
    )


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


class _ForegroundProfileFactory:
    """Validate a foreground profile identity before borrowing a Session."""

    __slots__ = ()
    _profile_id: str
    _product_label: ClassVar[str]
    _invalid_binding_code: ClassVar[str]
    _execution_claimed: Callable[[object], bool]

    @classmethod
    def _validated_profile_id(cls, profile_id: str) -> str:
        if not isinstance(profile_id, str) or _STABLE_ID.fullmatch(profile_id) is None:
            raise ValueError(f"{cls._product_label} hosted profile identity is invalid")
        return profile_id

    async def bind_profile(self, runtime: ProductProfileBindingV1) -> ProfileLeaseV1:
        return _BorrowedProfileLease.from_foreground(
            self._profile_id, runtime, label=self._product_label,
            invalid=lambda: RuntimeError(self._invalid_binding_code),
            execution_claimed=self._execution_claimed,
        )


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


_WORKER_ATTEMPT_ID = re.compile(r"[0-9a-f]{32}\Z")


@dataclass(frozen=True, slots=True)
class _HostedWorkerBindingFacts:
    """Frozen non-owning Worker facts visible to Product profile adapters."""

    binding_key: SessionBindingKeyV1
    receipt_fingerprint: str
    attempt_id: str
    owner_generation: int
    required: bool
    requested_owner: Literal["hosting"]
    effective_owner: Literal["hosting"]
    readiness: Literal["ready", "degraded"]
    status_code: str
    join_version: int = 1

    _binding_label = "AppHost"
    _expected_join_version = 1

    def __post_init__(self) -> None:
        label = self._binding_label
        if type(self.binding_key) is not SessionBindingKeyV1:
            raise TypeError(f"{label} binding key is invalid")
        if _CANARY_SHA256.fullmatch(self.receipt_fingerprint) is None:
            raise ValueError(f"{label} receipt fingerprint is invalid")
        if _WORKER_ATTEMPT_ID.fullmatch(self.attempt_id) is None:
            raise ValueError(f"{label} attempt identity is invalid")
        if type(self.owner_generation) is not int or self.owner_generation < 1:
            raise ValueError(f"{label} owner generation is invalid")
        if type(self.required) is not bool:
            raise TypeError(f"{label} requiredness is invalid")
        if self.requested_owner != "hosting" or self.effective_owner != "hosting":
            raise ValueError(f"{label} Worker owner is invalid")
        if self.readiness not in {"ready", "degraded"}:
            raise ValueError(f"{label} readiness is invalid")
        if self.required and self.readiness != "ready":
            raise ValueError(f"Required {label} Worker is not ready")
        if _CANARY_STABLE_CODE.fullmatch(self.status_code) is None:
            raise ValueError(f"{label} status code is invalid")
        if self.join_version != self._expected_join_version:
            raise ValueError(f"{label} Product join version is unsupported")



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

    _status_binding: ClassVar[type[_HostedWorkerBindingFacts]]

    def _project_status(
        self, key: SessionBindingKeyV1, receipt: ProductWorkerActivationReceiptV1,
        status: _HostedWorkerStatusT,
    ) -> _HostedWorkerBindingFacts:
        return self._status_binding(
            binding_key=key,
            receipt_fingerprint=receipt.fingerprint,
            attempt_id=cast(str, status.attempt_id),
            owner_generation=cast(int, status.owner_generation),
            required=status.required,
            requested_owner="hosting",
            effective_owner="hosting",
            readiness=cast(Literal["ready", "degraded"], status.readiness),
            status_code=status.code,
        )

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
