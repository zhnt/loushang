"""One exact hosted Worker attempt over the existing lifecycle authorities.

This layer serializes the original start/rollback/recover/close program. It
neither selects a Product nor creates authority, a second state machine, native
resources or durable facts. Products supply the labels, error types and policy.
"""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Awaitable, Callable, Mapping
from contextlib import suppress
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from typing import (
    Any,
    ClassVar,
    Generic,
    Literal,
    NoReturn,
    Protocol,
    Self,
    TypeVar,
    cast,
)

from loushang.harness.transcript._attached_discovery import _read_worker_session_locator
from loushang.harness.transcript.discovery import SessionDiscoveryMetadata
from loushang.hosting.contracts import ChildSessionHostingPort
from loushang.hosting.process_probe import (
    ProcessHostFactory as ProcessHostFactory,
)
from loushang.hosting.process_probe import (
    ProcessProbe,
    ProcessProbeOutputError,
    ProcessProbeResultError,
    python_module_probe_request,
)

from .. import _worker_probe_child
from ..runtime._owned_tasks import _UnpublishedProductOwners
from ._native_profile_bridge import (
    ProductWorkerNativeProfilePort,
    _bind_posix_static_contained_product_worker_profile,
    _bind_windows_lpac_contained_product_worker_profile,
    _WindowsLpacProductWorkerProfilePlan,
    _WindowsLpacProvisioningStateStore,
)
from .capability_query import (
    CapabilityQueryWorkerAdapter,
    CapabilityWorkerAdmissionV1,
    CapabilityWorkerAuthorityV1,
    CapabilityWorkerBindingV1,
    bind_capability_query_worker_adapter,
)
from .contracts import ManagedWorkerLaunchRequestV1, WorkerBindingError
from .gated_start import _ProductGatePort, bind_worker_gated_start_release
from .hosting_adapter import HostingManagedWorkerSessionAdapter
from .owner_selection import WorkerHostingActivationV1, WorkerSessionOwnerRouter
from .product_activation import (
    ProductWorkerActivationAuthorityPort,
    ProductWorkerActivationCoordinator,
    ProductWorkerActivationPolicyV1,
    ProductWorkerActivationReceiptV1,
)
from .session import ManagedWorkerSessionLaunchPort
from .supervisor import WorkerSupervisor

_WorkerReadiness = Literal[
    "current", "selected", "starting", "ready", "degraded", "unavailable", "rolled_back"
]


@dataclass(frozen=True, slots=True)
class _WorkerReadinessStatus:
    """Bounded readiness facts shared by Worker activation and Hosted joins."""

    code: str
    readiness: _WorkerReadiness
    required: bool
    requested_owner: Literal["current", "hosting"]
    effective_owner: Literal["current", "hosting"]
    receipt_fingerprint: str | None = None
    attempt_id: str | None = None
    owner_generation: int | None = None
    status_version: int = 1

    _status_label = "Worker"
    _expected_status_version = 1

    def __post_init__(self) -> None:
        label = self._status_label
        if not isinstance(self.code, str) or not self.code:
            raise ValueError(f"{label} status code is invalid")
        if self.readiness not in {
            "current",
            "selected",
            "starting",
            "ready",
            "degraded",
            "unavailable",
            "rolled_back",
        }:
            raise ValueError(f"{label} readiness is invalid")
        if type(self.required) is not bool:
            raise TypeError(f"{label} requiredness must be boolean")
        if self.requested_owner not in {"current", "hosting"} or (
            self.effective_owner not in {"current", "hosting"}
        ):
            raise ValueError(f"{label} owner is invalid")
        if (self.receipt_fingerprint is None) != (self.attempt_id is None):
            raise ValueError(f"{label} attempt identity is incomplete")
        if (self.attempt_id is None) != (self.owner_generation is None):
            raise ValueError(f"{label} generation identity is incomplete")
        if self.status_version != self._expected_status_version:
            raise ValueError(f"{label} status version is unsupported")

    def to_dict(self) -> dict[str, object]:
        return {
            "attemptId": self.attempt_id,
            "code": self.code,
            "effectiveOwner": self.effective_owner,
            "ownerGeneration": self.owner_generation,
            "readiness": self.readiness,
            "receiptFingerprint": self.receipt_fingerprint,
            "requestedOwner": self.requested_owner,
            "required": self.required,
            "statusVersion": self.status_version,
        }



class _LifecycleStatus(Protocol):
    @property
    def readiness(self) -> str: ...
    @property
    def effective_owner(self) -> str: ...


_StatusT = TypeVar("_StatusT", bound=_LifecycleStatus)
_AttemptT = TypeVar("_AttemptT", bound="_ProductWorkerAttemptLifecycle[Any]")
class _WorkerProductKey(Protocol):
    @property
    def product_id(self) -> str: ...

    @property
    def session_id(self) -> str: ...


_CandidateKeyT = TypeVar("_CandidateKeyT", bound=_WorkerProductKey)
_ActivationBindingT = TypeVar("_ActivationBindingT")


_NATIVE_PROBE_DIGESTS = {
    name: sha256(f"loushang-apphost-canary:{name}".encode("ascii")).hexdigest()
    for name in (
        "plugin",
        "reservation",
        "declaration",
        "configuration",
        "locator",
        "native-policy",
    )
}


def _native_probe_policy(
    *,
    product_id: str,
    session_id: str,
    selection_generation: int,
) -> ProductWorkerActivationPolicyV1:
    return ProductWorkerActivationPolicyV1(
        product_id=product_id,
        product_runtime_id=f"g10-runtime-{session_id}",
        product_scope_id=f"g10.session.{session_id}",
        session_id=session_id,
        session_route="selected",
        selected_locator_fingerprint=_NATIVE_PROBE_DIGESTS["locator"],
        selected_locator_revision=_NATIVE_PROBE_DIGESTS["locator"],
        plugin_id="apphost-canary",
        plugin_revision_digest=_NATIVE_PROBE_DIGESTS["plugin"],
        contribution_id="native-probe",
        reservation_fingerprint=_NATIVE_PROBE_DIGESTS["reservation"],
        declaration_fingerprint=_NATIVE_PROBE_DIGESTS["declaration"],
        worker_configuration_fingerprint=_NATIVE_PROBE_DIGESTS["configuration"],
        declared_required=True,
        effective_required=True,
        enabled=True,
        allowed_product_ids=(product_id,),
        allowed_contribution_ids=("native-probe",),
        requested_owner="hosting",
        owner_selection_generation=selection_generation,
        no_fallback=True,
        native_profile_id="native-canary-v1",
        native_profile_catalog_revision="g10-native-catalog-v1",
        allowed_native_profile_ids=("native-canary-v1",),
        expected_native_policy_closure_fingerprint=_NATIVE_PROBE_DIGESTS["native-policy"],
        product_policy_revision=f"g10-control-{selection_generation}",
        kill_switch_generation=max(0, selection_generation - 1),
    )


_ProbeStatusT = TypeVar("_ProbeStatusT", bound=_WorkerReadinessStatus)


class _NativeWorkerProbeAttempt(Generic[_ProbeStatusT]):
    """Own one disposable receipt, native probe and their settlement."""

    __slots__ = (
        "_cwd",
        "_failure_code",
        "_nonce",
        "_probe",
        "_receipt",
        "_status",
        "_timeout_seconds",
    )

    _status_type: type[_ProbeStatusT]
    _error_type: type[RuntimeError]
    _error: Callable[[str], RuntimeError]
    _code_prefix: str
    _attempt_fingerprint_domain: bytes

    def __init__(
        self,
        *,
        policy: Callable[[], ProductWorkerActivationPolicyV1],
        selection_generation: int,
        cwd: Path,
        timeout_seconds: float,
        probe: ProcessProbe,
    ) -> None:
        self._nonce = token_hex(16)
        self._receipt = ProductWorkerActivationReceiptV1(
            policy=policy(), issue_sequence=1, issue_nonce=token_hex(16),
        )
        make_status: Callable[..., _ProbeStatusT] = self._status_type
        self._status = make_status(
            code=f"{self._code_prefix}selected",
            readiness="selected",
            required=True,
            requested_owner="hosting",
            effective_owner="hosting",
            receipt_fingerprint=self._receipt.fingerprint,
            attempt_id=self._nonce,
            owner_generation=selection_generation,
        )
        self._cwd = cwd
        self._timeout_seconds = timeout_seconds
        self._probe = probe
        self._failure_code: str | None = None

    @property
    def status(self) -> _ProbeStatusT:
        return self._status

    @property
    def failure_code(self) -> str | None:
        return self._failure_code

    @property
    def attempt_fingerprint(self) -> str:
        return sha256(self._attempt_fingerprint_domain + self._nonce.encode("ascii")).hexdigest()

    def receipt_for_entrypoint(self, entrypoint: str) -> ProductWorkerActivationReceiptV1 | None:
        return self._receipt if entrypoint == "product" else None

    async def recover(self) -> tuple[str, ...]:
        return ("no_prior_owner_adopted",)

    def _failed(self, reason: str) -> RuntimeError:
        self._failure_code = self._code_prefix + reason
        return self._error(self._failure_code)

    async def start(self, *, correlation_id: str) -> _ProbeStatusT:
        if not correlation_id or self._probe.closed:
            raise self._failed("attempt_invalid")
        request = python_module_probe_request(
            _worker_probe_child.__name__, (self._nonce,), cwd=self._cwd,
        )
        if request is None:
            raise self._failed("python_unavailable")
        try:
            await self._probe.run_exact_line(
                request,
                line=_worker_probe_child.response_line(self._nonce).encode("ascii"),
                timeout_seconds=self._timeout_seconds,
            )
        except ProcessProbeOutputError as error:
            raise self._failed(f"protocol_{error.reason}") from None
        except ProcessProbeResultError as error:
            raise self._failed(error.reason) from None
        except TimeoutError as error:
            raise self._failed("timeout") from error
        except self._error_type as error:
            self._failure_code = getattr(error, "code")
            raise
        except asyncio.CancelledError:
            self._failure_code = f"{self._code_prefix}cancelled"
            raise
        except BaseException as error:
            raise self._failed("hosting_unavailable") from error
        self._status = replace(self._status, code=f"{self._code_prefix}ready", readiness="ready")
        return self._status

    async def close(self) -> None:
        if not await self._probe.close():
            raise self._failed("cleanup_incomplete") from None


_ProbeAttemptT = TypeVar("_ProbeAttemptT", bound=_NativeWorkerProbeAttempt[Any])
_ProbeReportT = TypeVar("_ProbeReportT")


class _ProbeReceiptBinding(Protocol):
    @property
    def receipt_fingerprint(self) -> str: ...


class _NativeWorkerProbeRun(Generic[_ProbeAttemptT, _ProbeReportT]):
    """Retain the admitted native attempt and report its settled evidence."""

    __slots__ = (
        "_attempt", "_attempt_type", "_cwd", "_probe", "_product_id", "_report",
        "_selection_generation", "_timeout_seconds",
    )
    locator_revision = _NATIVE_PROBE_DIGESTS["locator"]

    def __init__(
        self,
        *,
        product_id: str,
        selection_generation: int,
        cwd: Path,
        timeout_seconds: float,
        process_host_factory: ProcessHostFactory,
        attempt_type: type[_ProbeAttemptT],
        report: Callable[..., _ProbeReportT],
        max_output_bytes: int,
        max_transitions: int,
    ) -> None:
        self._probe = ProcessProbe(
            process_host_factory, max_output_bytes=max_output_bytes, max_transitions=max_transitions,
        )
        self._attempt_type = attempt_type
        self._product_id = product_id
        self._report = report
        self._selection_generation = selection_generation
        self._cwd = cwd
        self._timeout_seconds = timeout_seconds
        self._attempt: _ProbeAttemptT | None = None

    def _error(self, reason: str) -> RuntimeError:
        attempt_type = self._attempt_type
        return attempt_type._error(attempt_type._code_prefix + reason)

    def bind_attempt(
        self,
        *,
        admit_candidate: Callable[[], bool],
        session_id: str,
    ) -> _ProbeAttemptT:
        if self._attempt is not None or not admit_candidate():
            raise self._error("attempt_invalid")
        attempt = self._attempt_type(
            policy=lambda: _native_probe_policy(
                product_id=self._product_id, session_id=session_id,
                selection_generation=self._selection_generation,
            ),
            selection_generation=self._selection_generation,
            cwd=self._cwd,
            timeout_seconds=self._timeout_seconds,
            probe=self._probe,
        )
        self._attempt = attempt
        return attempt

    def cleanup_failure(self) -> RuntimeError:
        return self._error("cleanup_incomplete")

    def complete(self, binding: _ProbeReceiptBinding) -> _ProbeReportT:
        if self._attempt is None:
            raise self._error("attempt_missing")
        backend = self._probe.require_observed_backend("published", "exited", "closed")
        return self._outcome(
            "ready", self._attempt_type._code_prefix + "ready",
            receipt_fingerprint=binding.receipt_fingerprint, backend=backend,
        )

    def failed(self, error: BaseException, cleanup_complete: bool) -> _ProbeReportT:
        attempt = self._attempt
        prefix = self._attempt_type._code_prefix
        if not cleanup_complete:
            code = prefix + "cleanup_incomplete"
        elif attempt is not None and attempt.failure_code is not None:
            code = attempt.failure_code
        elif isinstance(error, self._attempt_type._error_type):
            code = getattr(error, "code")
        elif isinstance(error, ProcessProbeResultError):
            code = prefix + error.reason
        else:
            code = prefix + "runtime_unavailable"
        return self._outcome(
            "failed",
            code,
            receipt_fingerprint=None if attempt is None else attempt._receipt.fingerprint,
            backend=self._probe.backend_id(),
        )

    def _outcome(
        self,
        state: Literal["ready", "failed"],
        code: str,
        *,
        receipt_fingerprint: str | None,
        backend: str | None,
    ) -> _ProbeReportT:
        attempt = self._attempt
        return self._report(
            operation="run",
            state=state,
            code=code,
            selection_generation=self._selection_generation,
            receipt_fingerprint=receipt_fingerprint,
            attempt_fingerprint=None if attempt is None else attempt.attempt_fingerprint,
            hosting_backend_id=backend,
            hosting_transitions=tuple(self._probe.transitions),
        )


def _project_worker_attempt_status(
    status_type: Callable[..., _StatusT],
    *,
    code: str,
    readiness: _WorkerReadiness,
    policy: ProductWorkerActivationPolicyV1,
    receipt: ProductWorkerActivationReceiptV1,
    request: ManagedWorkerLaunchRequestV1,
    requested_owner: Literal["current", "hosting"],
    effective_owner: Literal["current", "hosting"] = "hosting",
) -> _StatusT:
    """Report a selected attempt from its existing policy and launch identity."""
    return status_type(
        code=code,
        readiness=readiness,
        required=policy.effective_required,
        requested_owner=requested_owner,
        effective_owner=effective_owner,
        receipt_fingerprint=receipt.fingerprint,
        attempt_id=request.identity.attempt_id,
        owner_generation=request.identity.owner_generation,
    )


class _BoundProductWorkerAttempt(Generic[_StatusT]):
    """Adopt the returned close capability before inspecting attempt state."""

    __slots__ = (
        "_close",
        "_close_lock",
        "_closed",
        "_status_owner",
    )

    _status_type: type[_StatusT]
    _failure: Callable[[str], RuntimeError]

    def __init__(self, raw: object) -> None:
        close = getattr(raw, "close", None)
        if not inspect.iscoroutinefunction(close):
            raise self._failure("attempt_close_invalid")
        self._close = cast(Callable[[], Awaitable[None]], close)
        self._close_lock = asyncio.Lock()
        self._closed = False
        self._status_owner: object | None = raw

    async def activate_unpublished(
        self: Self,
        owners: _UnpublishedProductOwners[Self],
        key: _CandidateKeyT,
        *,
        require_receipt: Callable[[ProductWorkerActivationReceiptV1, _CandidateKeyT], None],
        bind_status: Callable[[
            _CandidateKeyT, ProductWorkerActivationReceiptV1, _StatusT
        ], _ActivationBindingT],
        correlation_id_factory: Callable[[], str],
        product_error: type[RuntimeError],
    ) -> _ActivationBindingT:
        """Keep the attempt owned from effect binding through recovery and start."""

        owners.adopt(self)
        try:
            raw = self._status_owner
            if raw is None:
                raise self._failure("attempt_invalid")
            read_receipt = getattr(raw, "receipt_for_entrypoint", None)
            recover = getattr(raw, "recover", None)
            start = getattr(raw, "start", None)
            if (
                not callable(read_receipt)
                or not inspect.iscoroutinefunction(recover)
                or not inspect.iscoroutinefunction(start)
            ):
                raise self._failure("attempt_invalid")

            receipt = read_receipt("product")
            if type(receipt) is not ProductWorkerActivationReceiptV1:
                raise self._failure("receipt_required")
            require_receipt(receipt, key)
            recovered = await recover()
            if (
                not isinstance(recovered, tuple)
                or not recovered
                or any(not isinstance(item, str) or not item for item in recovered)
            ):
                raise self._failure("recovery_invalid")
            correlation_id = correlation_id_factory()
            if (
                not isinstance(correlation_id, str)
                or not correlation_id
                or len(correlation_id.encode("utf-8")) > 128
                or any(character.isspace() for character in correlation_id)
            ):
                raise self._failure("correlation_invalid")
            status = self._checked_status(await start(correlation_id=correlation_id))
            binding = bind_status(key, receipt, status)
            if self.status != status:
                raise self._failure("status_changed")
        except BaseException as error:
            await owners.abort(
                self, failure=self._failure("cleanup_incomplete"), join_close=True,
            )
            if isinstance(error, (asyncio.CancelledError, product_error)):
                raise
            raise self._failure("runtime_unavailable") from None
        owners.publish(self)
        return binding

    @property
    def status(self) -> _StatusT:
        raw = self._status_owner
        if raw is None:
            raise self._failure("attempt_closed")
        try:
            value = getattr(raw, "status")
        except BaseException:
            raise self._failure("status_invalid") from None
        return self._checked_status(value)

    def _checked_status(self, value: object) -> _StatusT:
        if type(value) is not self._status_type:
            raise self._failure("status_invalid")
        return cast(_StatusT, value)

    async def close(self) -> None:
        async with self._close_lock:
            if self._closed:
                return
            await self._close()
            self._closed = True
            self._status_owner = None



_JoinedRuntimeT = TypeVar("_JoinedRuntimeT")


class _ProductWorkerRuntimeJoin(Generic[_StatusT]):
    """Own one explicitly selected Worker's handoff and retained cleanup."""

    __slots__ = ("_correlation_id_factory", "_create_attempt", "_unpublished")
    _join_attempt_type: type[_BoundProductWorkerAttempt[_StatusT]]
    _join_error_type: type[RuntimeError]
    _join_product_id: str
    _join_label: str

    def __init__(
        self, attempt_factory: object, *, correlation_id_factory: Callable[[], str] | None,
    ) -> None:
        create_attempt = getattr(attempt_factory, "create_attempt", None)
        if not callable(create_attempt) or inspect.iscoroutinefunction(create_attempt):
            raise TypeError(f"{self._join_label} attempt factory must be synchronous")
        if correlation_id_factory is not None and not callable(correlation_id_factory):
            raise TypeError(f"{self._join_label} correlation id factory is invalid")
        self._create_attempt = create_attempt
        self._correlation_id_factory = correlation_id_factory or (lambda: token_hex(16))
        self._unpublished = _UnpublishedProductOwners[_BoundProductWorkerAttempt[_StatusT]]()

    @property
    def pending_cleanup_count(self) -> int:
        return self._unpublished.pending_count

    async def _create_worker_runtime(
        self, *,
        read_candidate: Callable[[], tuple[_CandidateKeyT, object]],
        require_receipt: Callable[[ProductWorkerActivationReceiptV1, _CandidateKeyT], None],
        bind_status: Callable[
            [_CandidateKeyT, ProductWorkerActivationReceiptV1, _StatusT], _ActivationBindingT
        ],
        runtime_type: Callable[[_BoundProductWorkerAttempt[_StatusT], _ActivationBindingT], _JoinedRuntimeT],
    ) -> _JoinedRuntimeT:
        await self.settle_pending_cleanup()
        key, opaque = read_candidate()
        attempt_type = self._join_attempt_type
        if key.product_id != self._join_product_id:
            raise attempt_type._failure("product_mismatch")
        raw = self._create_attempt(binding_key=key, opaque_session_binding=opaque)
        try:
            owner = attempt_type(raw)
        except BaseException:
            raise attempt_type._failure("attempt_unowned") from None
        binding = await owner.activate_unpublished(
            self._unpublished, key, require_receipt=require_receipt, bind_status=bind_status,
            correlation_id_factory=self._correlation_id_factory,
            product_error=self._join_error_type,
        )
        return runtime_type(owner, binding)

    async def settle_pending_cleanup(self) -> None:
        if not await self._unpublished.retry_cleanup():
            raise self._join_attempt_type._failure("cleanup_incomplete")

    async def close(self) -> None:
        await self.settle_pending_cleanup()


class _JoinedWorkerStatus(_LifecycleStatus, Protocol):
    @property
    def code(self) -> str: ...

    @property
    def receipt_fingerprint(self) -> str | None: ...

    @property
    def attempt_id(self) -> str | None: ...

    @property
    def owner_generation(self) -> int | None: ...

    @property
    def required(self) -> bool: ...

    @property
    def requested_owner(self) -> str: ...


def _require_worker_join_receipt(
    receipt: ProductWorkerActivationReceiptV1, key: _WorkerProductKey, *,
    failure: Callable[[str], RuntimeError],
) -> None:
    policy = receipt.policy
    if (
        policy.product_id != key.product_id
        or policy.session_id != key.session_id
        or not policy.enabled
        or policy.requested_owner != "hosting"
        or not policy.no_fallback
    ):
        raise failure("receipt_mismatch")


def _require_worker_join_status(
    receipt: ProductWorkerActivationReceiptV1, status: _JoinedWorkerStatus, *,
    failure: Callable[[str], RuntimeError],
) -> None:
    policy = receipt.policy
    if (
        status.receipt_fingerprint != receipt.fingerprint
        or status.attempt_id is None
        or status.owner_generation != policy.owner_selection_generation
        or status.required != policy.effective_required
        or status.requested_owner != "hosting"
        or status.effective_owner != "hosting"
        or status.readiness not in {"ready", "degraded"}
        or (policy.effective_required and status.readiness != "ready")
    ):
        raise failure("status_mismatch")


class _StartGatePort(_ProductGatePort, Protocol):
    @property
    def start_gate_read_fd(self) -> int: ...

    @property
    def receipt_owner(self) -> object: ...

    @property
    def receipt_fingerprint(self) -> str: ...

    @property
    def attempt_id(self) -> str: ...

    @property
    def worker_identity_fingerprint(self) -> str: ...


class _WorkerDomainPort(Protocol):
    """Capability-owner operations needed by the Product composition."""

    async def publish(
        self,
        *,
        adapter: CapabilityQueryWorkerAdapter,
        admission: CapabilityWorkerAdmissionV1,
        receipt_fingerprint: str,
        attempt_id: str,
        owner_generation: int,
    ) -> None: ...

    async def fence_attempt(
        self, *, receipt_fingerprint: str, attempt_id: str, owner_generation: int
    ) -> None: ...

    async def revoke_and_drain(
        self, *, receipt_fingerprint: str, attempt_id: str, owner_generation: int
    ) -> None: ...

    async def settle_readiness(
        self, *, required: bool, ready: bool, code: str
    ) -> None: ...

    async def issue_current(self, *, prior_receipt_fingerprint: str) -> object: ...


class _WorkerCleanupPort(Protocol):
    """Platform owner that records settlement or durable cleanup debt."""

    async def settle(
        self,
        *,
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1,
        protocol_terminal: bool,
        domain_retired: bool,
        native_containment_witness: object | None = None,
    ) -> None: ...


class _WorkerRecoveryPort(Protocol):
    """Durable recovery drill owned by the injected lifecycle authorities."""

    async def recover(
        self,
        *,
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1,
    ) -> tuple[str, ...]: ...


def _require_worker_machine_identity(
    value: object, *, name: str, failure: Callable[[str, str], RuntimeError]
) -> None:
    if (
        not isinstance(value, str)
        or not value
        or len(value.encode("utf-8")) > 128
        or any(character.isspace() for character in value)
    ):
        raise failure(
            f"Worker {name} is invalid",
            "worker_machine_identity_invalid",
        )


def _require_worker_composition_digest(
    value: object, *, name: str, failure: Callable[[str, str], RuntimeError]
) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise failure(
            f"Worker {name} is invalid",
            "worker_composition_digest_invalid",
        )


def _unavailable_worker_attempt(required: bool) -> tuple[str, _WorkerReadiness]:
    if required:
        return "worker_required_unavailable", "unavailable"
    return "worker_optional_degraded", "degraded"


def _classify_worker_attempt_route(
    policy: ProductWorkerActivationPolicyV1 | None,
    receipt: ProductWorkerActivationReceiptV1 | None,
    *,
    product_id: str,
    has_start_gate: bool,
    reject: Callable[[str], NoReturn],
    invalid_policy: str,
) -> tuple[str, _WorkerReadiness] | None:
    """Settle closed routes before validating or binding any attempt owners."""
    if policy is None:
        if receipt is not None or has_start_gate:
            reject("product_missing")
        return "worker_product_missing", "current"
    if not isinstance(policy, ProductWorkerActivationPolicyV1):
        raise TypeError(invalid_policy)
    if policy.product_id != product_id:
        reject("product_mismatch")
    if not policy.enabled or policy.requested_owner == "current":
        if receipt is not None or has_start_gate:
            reject("disabled_receipt_present")
        return "worker_disabled_by_policy", "current"
    if receipt is None:
        if has_start_gate:
            reject("start_gate_receipt_missing")
        return _unavailable_worker_attempt(policy.effective_required)
    if not isinstance(receipt, ProductWorkerActivationReceiptV1) or receipt.policy != policy:
        reject("receipt_mismatch")
    return None


def _validate_worker_attempt_session(
    policy: ProductWorkerActivationPolicyV1,
    *,
    session_discovery: SessionDiscoveryMetadata | None,
    validate_product_session: Callable[[], None] | None,
    session_fingerprint: Callable[[SessionDiscoveryMetadata], str],
    invalid_validator: str,
    failure: Callable[[str, str], RuntimeError],
    reject: Callable[[str], NoReturn],
) -> None:
    if policy.session_route == "selected" and not callable(validate_product_session):
        reject("session_product_evidence_missing")
    if validate_product_session is not None:
        if not callable(validate_product_session):
            raise TypeError(invalid_validator)
        try:
            validate_product_session()
        except BaseException as exc:
            raise failure(
                "Worker Session Product profile was rejected", "worker_session_product_mismatch"
            ) from exc
    if policy.session_route == "new":
        if session_discovery is not None:
            reject("new_session_has_locator")
        return
    _read_worker_session_locator(
        session_discovery,
        policy.session_id,
        fingerprint=session_fingerprint,
        reject=reject,
        expected=(policy.selected_locator_revision, policy.selected_locator_fingerprint),
    )


def _bind_product_worker_attempt(
    *,
    attempt_type: type[_AttemptT],
    product_id: str,
    product_label: str,
    policy: ProductWorkerActivationPolicyV1 | None,
    receipt: ProductWorkerActivationReceiptV1 | None,
    session_discovery: SessionDiscoveryMetadata | None,
    validate_product_session: Callable[[], None] | None,
    session_fingerprint: Callable[[SessionDiscoveryMetadata], str],
    posix_profile_id: str,
    windows_profile_id: str,
    failure: Callable[[str, str], RuntimeError],
    error_code_prefix: str,
    start_gate: _StartGatePort | None,
    start_gate_types: Callable[[], tuple[type[_StartGatePort] | None, type[RuntimeError]]],
    authority: ProductWorkerActivationAuthorityPort | None,
    evidence_authority: object | None,
    trusted_evidence_authority_id: str | None,
    trusted_evidence_authority_fingerprint: str | None,
    activation_state_store: object | None,
    restart_budget: int,
    supervisor: WorkerSupervisor | None,
    worker_request: ManagedWorkerLaunchRequestV1 | None,
    current_owner: ManagedWorkerSessionLaunchPort | None,
    hosting: object | None,
    containment_launcher_path: str | None,
    containment_launcher_sha256: str | None,
    containment_profile_sha256: str | None,
    windows_lpac_plan: _WindowsLpacProductWorkerProfilePlan | None,
    windows_platform_imports: tuple[str, ...] | None,
    native_provisioning_state_store: object | None,
    capability_binding: CapabilityWorkerBindingV1 | None,
    capability_authority_reader: Callable[[], CapabilityWorkerAuthorityV1] | None,
    domain: _WorkerDomainPort | None,
    cleanup: _WorkerCleanupPort | None,
    recovery: _WorkerRecoveryPort | None,
    host_identity: str | None,
    boot_identity: str | None,
) -> _AttemptT:
    """Classify, verify and bind one attempt to its original lifecycle owner."""

    request = worker_request

    def binding_failure(message: str, reason: str) -> RuntimeError:
        return failure(message, error_code_prefix + reason)

    def reject(reason: str) -> NoReturn:
        raise binding_failure("Worker canary composition was rejected", reason)

    def reject_session(reason: str) -> NoReturn:
        reject("worker_" + reason)

    inactive = _classify_worker_attempt_route(
        policy, receipt, product_id=product_id, has_start_gate=start_gate is not None,
        reject=reject_session,
        invalid_policy=f"{product_label} Worker canary requires typed Product policy",
    )
    if inactive is not None:
        reason, readiness = inactive
        return attempt_type._for_current_owner(
            code=error_code_prefix + reason, policy=policy, readiness=readiness,
        )

    assert policy is not None and receipt is not None
    _validate_worker_attempt_session(
        policy, session_discovery=session_discovery,
        validate_product_session=validate_product_session, session_fingerprint=session_fingerprint,
        invalid_validator=f"{product_label} Worker Session validator is invalid",
        failure=binding_failure, reject=reject_session,
    )
    start_gate_type, start_gate_error = start_gate_types()

    if policy.native_profile_id not in (posix_profile_id, windows_profile_id):
        reject("worker_native_profile_unsupported")
    _require_worker_machine_identity(host_identity, name="host identity", failure=binding_failure)
    _require_worker_machine_identity(boot_identity, name="boot identity", failure=binding_failure)
    if authority is None or any(
        not callable(getattr(authority, name, None))
        for name in (
            "serialized_admission",
            "current_witness",
            "latch_kill_switch",
        )
    ):
        reject("worker_composition_incomplete")
    if evidence_authority is None or any(
        not callable(getattr(evidence_authority, name, None))
        for name in (
            "verify_tree_settlement",
            "verify_changed_boot_absence",
            "verify_registered_lease_expired",
        )
    ):
        reject("worker_composition_incomplete")
    if (
        policy.native_profile_id == windows_profile_id
        and not callable(
            getattr(evidence_authority, "verify_native_containment_settlement", None)
        )
    ):
        reject("worker_composition_incomplete")
    _require_worker_machine_identity(
        trusted_evidence_authority_id,
        name="cleanup evidence authority identity",
        failure=binding_failure,
    )
    _require_worker_composition_digest(
        trusted_evidence_authority_fingerprint,
        name="cleanup evidence authority fingerprint",
        failure=binding_failure,
    )
    if activation_state_store is None or any(
        not callable(getattr(activation_state_store, name, None))
        for name in ("load", "compare_and_swap")
    ):
        reject("worker_composition_incomplete")
    if type(restart_budget) is not int or restart_budget < 0:
        reject("worker_composition_incomplete")
    if not isinstance(supervisor, WorkerSupervisor):
        reject("worker_composition_incomplete")
    if not isinstance(request, ManagedWorkerLaunchRequestV1):
        reject("worker_composition_incomplete")
    if supervisor.identity != request.identity:
        reject("worker_supervisor_identity_mismatch")
    if not callable(getattr(current_owner, "start", None)) or hosting is None:
        reject("worker_composition_incomplete")
    _require_worker_composition_digest(
        containment_launcher_sha256,
        name="containment launcher digest",
        failure=binding_failure,
    )
    _require_worker_composition_digest(
        containment_profile_sha256,
        name="containment profile digest",
        failure=binding_failure,
    )
    if policy.native_profile_id == posix_profile_id:
        if (
            not isinstance(containment_launcher_path, str)
            or not containment_launcher_path
            or windows_lpac_plan is not None
            or windows_platform_imports is not None
            or native_provisioning_state_store is not None
        ):
            reject("worker_composition_incomplete")
    elif (
        containment_launcher_path is not None
        or type(windows_lpac_plan) is not _WindowsLpacProductWorkerProfilePlan
        or not isinstance(windows_platform_imports, tuple)
        or not windows_platform_imports
        or any(
            not isinstance(name, str) or not name for name in windows_platform_imports
        )
        or native_provisioning_state_store is None
        or any(
            not callable(getattr(native_provisioning_state_store, name, None))
            for name in ("load", "compare_and_swap")
        )
        or native_provisioning_state_store is activation_state_store
    ):
        reject("worker_composition_incomplete")
    if (
        policy.native_profile_id == windows_profile_id
        and cast(
            _WindowsLpacProductWorkerProfilePlan,
            windows_lpac_plan,
        ).containment_profile_sha256
        != containment_profile_sha256
    ):
        reject("worker_native_provisioning_fingerprint_mismatch")
    if not isinstance(capability_binding, CapabilityWorkerBindingV1) or not callable(
        capability_authority_reader
    ):
        reject("worker_composition_incomplete")
    for owner, methods in (
        (
            domain,
            (
                "publish",
                "fence_attempt",
                "revoke_and_drain",
                "settle_readiness",
                "issue_current",
            ),
        ),
        (cleanup, ("settle",)),
        (recovery, ("recover",)),
    ):
        if owner is None or any(
            not callable(getattr(owner, method, None)) for method in methods
        ):
            reject("worker_composition_incomplete")
    identity = request.identity
    if not ProductWorkerActivationPolicyV1._matches_launch_identity(policy, identity):
        reject("worker_request_identity_mismatch")
    if (
        not CapabilityWorkerBindingV1._matches_launch_contribution(
            capability_binding, identity
        )
        or capability_binding.authority.product_policy_revision != policy.product_policy_revision
    ):
        reject("worker_capability_binding_mismatch")

    if start_gate is not None and (
        type(start_gate) is not start_gate_type
        or policy.native_profile_id != posix_profile_id
        or start_gate.receipt_owner is not authority
        or start_gate.receipt_fingerprint != receipt.fingerprint
        or start_gate.attempt_id != request.identity.attempt_id
        or start_gate.worker_identity_fingerprint != request.identity.fingerprint
    ):
        reject("worker_start_gate_binding_mismatch")
    assert trusted_evidence_authority_id is not None
    assert trusted_evidence_authority_fingerprint is not None
    assert containment_launcher_sha256 is not None
    assert containment_profile_sha256 is not None
    try:
        if policy.native_profile_id == posix_profile_id:
            assert containment_launcher_path is not None
            native_profile = _bind_posix_static_contained_product_worker_profile(
                receipt=receipt,
                worker_request=request,
                native_profile_catalog_revision=policy.native_profile_catalog_revision,
                launcher_path=containment_launcher_path,
                launcher_sha256=containment_launcher_sha256,
                containment_profile_sha256=containment_profile_sha256,
                start_gate_read_fd=(
                    None if start_gate is None else start_gate.start_gate_read_fd
                ),
            )
        else:
            assert windows_lpac_plan is not None
            assert windows_platform_imports is not None
            native_profile = _bind_windows_lpac_contained_product_worker_profile(
                receipt=receipt,
                worker_request=request,
                plan=windows_lpac_plan,
                platform_imports=windows_platform_imports,
                provisioning_state_store=cast(
                    _WindowsLpacProvisioningStateStore, native_provisioning_state_store
                ),
            )
    except WorkerBindingError as exc:
        raise failure("Worker native profile was rejected", exc.code) from exc
    except start_gate_error as exc:
        raise failure("Worker start gate is unavailable", getattr(exc, "code")) from exc
    except (TypeError, ValueError) as exc:
        raise binding_failure(
            "Worker native profile configuration was rejected",
            "worker_native_profile_configuration_invalid",
        ) from exc
    try:
        coordinator = ProductWorkerActivationCoordinator(
            authority=authority,
            evidence_authority=evidence_authority,
            trusted_evidence_authority_id=trusted_evidence_authority_id,
            trusted_evidence_authority_fingerprint=(
                trusted_evidence_authority_fingerprint
            ),
            state_store=activation_state_store,
            restart_budget=restart_budget,
        )
    except Exception as exc:
        raise binding_failure(
            "Worker activation composition was rejected",
            "worker_activation_composition_rejected",
        ) from exc
    session_port = WorkerSessionOwnerRouter(
        current=cast(ManagedWorkerSessionLaunchPort, current_owner),
        hosting=HostingManagedWorkerSessionAdapter(
            hosting=cast(ChildSessionHostingPort, hosting),
            preparation=native_profile,
            start_gate=(
                None
                if start_gate is None
                else bind_worker_gated_start_release(start_gate)
            ),
        ),
        activation=WorkerHostingActivationV1(owner="hosting"),
    )
    return attempt_type(
        policy=policy,
        receipt=receipt,
        coordinator=coordinator,
        supervisor=supervisor,
        request=request,
        session_port=session_port,
        native_profile=native_profile,
        capability_binding=capability_binding,
        capability_authority_reader=capability_authority_reader,
        domain=domain,
        cleanup=cleanup,
        recovery=recovery,
        host_identity=host_identity,
        boot_identity=boot_identity,
        status=_project_worker_attempt_status(
            attempt_type._status_type,
            code=error_code_prefix + "worker_selected",
            readiness="selected",
            policy=policy,
            receipt=receipt,
            request=request,
            requested_owner="hosting",
        ),
        start_gate=start_gate,
    )


class _ActivationAdmissionLease(Protocol):
    def __enter__(self) -> _ActivationAdmissionLease: ...

    def __exit__(self, *error: object) -> object: ...

    def begin_effect(self) -> None: ...


_ROLLBACK_STEPS = (
    "R1-LATCH-FUTURE",
    "R2-FENCE-ATTEMPTS",
    "R3-REVOKE-DRAIN",
    "R4-TERMINATE-TREE",
    "R5-SETTLE-OR-DEBT",
    "R6-SETTLE-READINESS",
    "R7-ISSUE-CURRENT",
)
_RECOVERY_STEPS = (
    "V1-PRIOR-ABSENT",
    "V2-EXACT-REAPED",
    "V3-SAMEBOOT-UNKNOWN",
    "V4-CHANGEDBOOT-ABSENT",
    "V5-BUDGET-EXHAUSTED",
    "V6-HOST-RESTART",
)


class _ProductWorkerAttemptLifecycle(Generic[_StatusT]):
    _status_type: type[_StatusT]
    _entrypoints: ClassVar[tuple[str, ...]]
    _lifecycle_code_prefix: ClassVar[str]
    _lifecycle_messages: ClassVar[Mapping[str, str]]
    _make_lifecycle_error: ClassVar[Callable[..., RuntimeError]]

    def __init__(
        self,
        *,
        policy: ProductWorkerActivationPolicyV1 | None,
        receipt: ProductWorkerActivationReceiptV1 | None,
        coordinator: ProductWorkerActivationCoordinator | None,
        supervisor: WorkerSupervisor | None,
        request: ManagedWorkerLaunchRequestV1 | None,
        session_port: WorkerSessionOwnerRouter | None,
        native_profile: ProductWorkerNativeProfilePort | None,
        capability_binding: CapabilityWorkerBindingV1 | None,
        capability_authority_reader: Callable[[], CapabilityWorkerAuthorityV1] | None,
        domain: _WorkerDomainPort | None,
        cleanup: _WorkerCleanupPort | None,
        recovery: _WorkerRecoveryPort | None,
        host_identity: str | None,
        boot_identity: str | None,
        status: _StatusT,
        start_gate: _StartGatePort | None = None,
    ) -> None:
        self._policy = policy
        self._receipt = receipt
        self._coordinator = coordinator
        self._supervisor = supervisor
        self._request = request
        self._session_port = session_port
        self._native_profile = native_profile
        self._capability_binding = capability_binding
        self._capability_authority_reader = capability_authority_reader
        self._domain = domain
        self._cleanup = cleanup
        self._recovery = recovery
        self._host_identity = host_identity
        self._boot_identity = boot_identity
        self._status = status
        self._start_gate = start_gate
        self._adapter: CapabilityQueryWorkerAdapter | None = None
        self._operation_lock = asyncio.Lock()
        self._closed = False

    @classmethod
    def _for_current_owner(
        cls, *, policy: ProductWorkerActivationPolicyV1 | None, code: str,
        readiness: _WorkerReadiness,
    ) -> Self:
        """Represent a classified current route and its original readiness."""
        required = False if policy is None else policy.effective_required
        requested_owner: Literal["current", "hosting"] = (
            "current" if policy is None else policy.requested_owner
        )
        if readiness != "current":
            requested_owner = "hosting"
        make_status: Callable[..., _StatusT] = cls._status_type
        return cls(
            policy=policy,
            receipt=None,
            coordinator=None,
            supervisor=None,
            request=None,
            session_port=None,
            native_profile=None,
            capability_binding=None,
            capability_authority_reader=None,
            domain=None,
            cleanup=None,
            recovery=None,
            host_identity=None,
            boot_identity=None,
            status=make_status(
                code=code, readiness=readiness, required=required,
                requested_owner=requested_owner, effective_owner="current",
            ),
        )

    @property
    def status(self) -> _StatusT:
        return self._status

    def receipt_for_entrypoint(
        self, entrypoint: str
    ) -> ProductWorkerActivationReceiptV1 | None:
        """Return the attempt's immutable receipt to an admitted entrypoint."""
        if entrypoint not in self._entrypoints:
            raise self._lifecycle_error(
                "entrypoint_unsupported",
                code=self._lifecycle_code("worker_entrypoint_unsupported"),
            )
        return self._receipt

    async def start(self, *, correlation_id: str) -> _StatusT:
        """Start, handshake, admit, and publish exactly one Hosting attempt."""
        async with self._operation_lock:
            if self._closed:
                raise self._lifecycle_error(
                    "closed", code=self._lifecycle_code("worker_closed")
                )
            if self._status.readiness == "ready":
                return self._status
            if self._status.effective_owner != "hosting":
                return self._status
            if self._start_gate is not None:
                try:
                    self._start_gate.start_gate_read_fd
                except RuntimeError as exc:
                    raise self._lifecycle_error(
                        "gate_consumed",
                        code=self._lifecycle_code("worker_start_gate_consumed"),
                    ) from exc
            self._require_selected_components()
            policy = cast(ProductWorkerActivationPolicyV1, self._policy)
            receipt = cast(ProductWorkerActivationReceiptV1, self._receipt)
            coordinator = cast(ProductWorkerActivationCoordinator, self._coordinator)
            supervisor = cast(WorkerSupervisor, self._supervisor)
            request = cast(ManagedWorkerLaunchRequestV1, self._request)
            session_port = cast(WorkerSessionOwnerRouter, self._session_port)
            domain = cast(_WorkerDomainPort, self._domain)
            decision = coordinator.evaluate(policy, receipt)
            if decision.get("reason") != "admitted":
                if self._start_gate is not None:
                    self._start_gate.close()
                return await self._settle_closed_decision(
                    code=self._lifecycle_reason(decision.get("reason"))
                )
            self._status = self._attempt_status(
                code=self._lifecycle_code("worker_starting"), readiness="starting"
            )
            effect_started = False
            domain_publish_started = False
            try:
                lease = cast(
                    _ActivationAdmissionLease,
                    coordinator.admission(
                        policy=policy,
                        receipt=receipt,
                        attempt_id=request.identity.attempt_id,
                        owner_generation=request.identity.owner_generation,
                        host_identity=cast(str, self._host_identity),
                        boot_identity=cast(str, self._boot_identity),
                        cleanup_contract_version=cast(
                            ProductWorkerNativeProfilePort, self._native_profile
                        ).cleanup_contract_version,
                    ),
                )
                with lease:
                    lease.begin_effect()
                    effect_started = True
                await supervisor.start_session(
                    session_port=session_port,
                    launch_request=request,
                    correlation_id=correlation_id,
                )
                adapter = bind_capability_query_worker_adapter(
                    supervisor=supervisor,
                    binding=cast(CapabilityWorkerBindingV1, self._capability_binding),
                    authority_reader=cast(
                        Callable[[], CapabilityWorkerAuthorityV1],
                        self._capability_authority_reader,
                    ),
                    enabled=True,
                )
                admission = adapter.admit()
                coordinator.publish(
                    receipt=receipt,
                    attempt_id=request.identity.attempt_id,
                    owner_generation=request.identity.owner_generation,
                    realized_native_policy_closure_fingerprint=cast(
                        ProductWorkerNativeProfilePort, self._native_profile
                    ).realized_native_policy_closure_fingerprint,
                    native_profile_catalog_revision=policy.native_profile_catalog_revision,
                    native_profile_id=policy.native_profile_id,
                )
                domain_publish_started = True
                await domain.publish(
                    adapter=adapter,
                    admission=admission,
                    receipt_fingerprint=receipt.fingerprint,
                    attempt_id=request.identity.attempt_id,
                    owner_generation=request.identity.owner_generation,
                )
                self._adapter = adapter
                await domain.settle_readiness(
                    required=policy.effective_required,
                    ready=True,
                    code=self._lifecycle_code("worker_ready"),
                )
                self._status = self._attempt_status(
                    code=self._lifecycle_code("worker_ready"), readiness="ready"
                )
                return self._status
            except asyncio.CancelledError:
                if self._start_gate is not None:
                    self._start_gate.close()
                if effect_started:
                    await self._reclaim_failed_attempt(
                        domain_publish_started=domain_publish_started
                    )
                raise
            except BaseException as exc:
                if self._start_gate is not None:
                    self._start_gate.close()
                if effect_started:
                    await self._reclaim_failed_attempt(
                        domain_publish_started=domain_publish_started
                    )
                reason, readiness = _unavailable_worker_attempt(policy.effective_required)
                code = self._lifecycle_code(reason)
                self._status = self._attempt_status(code=code, readiness=readiness)
                await domain.settle_readiness(
                    required=policy.effective_required, ready=False, code=code
                )
                if policy.effective_required:
                    raise self._lifecycle_error("required_start", code=code) from exc
                return self._status

    @property
    def rollback_steps(self) -> tuple[str, ...]:
        return _ROLLBACK_STEPS

    @property
    def recovery_steps(self) -> tuple[str, ...]:
        return _RECOVERY_STEPS

    async def rollback(self) -> _StatusT:
        """Run the fixed latch-first rollback sequence without same-attempt fallback."""
        async with self._operation_lock:
            if self._closed:
                raise self._lifecycle_error(
                    "closed", code=self._lifecycle_code("worker_closed")
                )
            if self._start_gate is not None:
                self._start_gate.close()
            self._require_selected_components()
            policy = cast(ProductWorkerActivationPolicyV1, self._policy)
            receipt = cast(ProductWorkerActivationReceiptV1, self._receipt)
            coordinator = cast(ProductWorkerActivationCoordinator, self._coordinator)
            supervisor = cast(WorkerSupervisor, self._supervisor)
            request = cast(ManagedWorkerLaunchRequestV1, self._request)
            domain = cast(_WorkerDomainPort, self._domain)
            cleanup = cast(_WorkerCleanupPort, self._cleanup)
            session_port = cast(WorkerSessionOwnerRouter, self._session_port)
            coordinator.latch_kill_switch(
                expected_generation=policy.kill_switch_generation
            )
            session_port.rollback_to_current()
            await domain.fence_attempt(
                receipt_fingerprint=receipt.fingerprint,
                attempt_id=request.identity.attempt_id,
                owner_generation=request.identity.owner_generation,
            )
            await domain.revoke_and_drain(
                receipt_fingerprint=receipt.fingerprint,
                attempt_id=request.identity.attempt_id,
                owner_generation=request.identity.owner_generation,
            )
            coordinator.retire_exact(
                receipt=receipt,
                attempt_id=request.identity.attempt_id,
                owner_generation=request.identity.owner_generation,
            )
            await supervisor.fence(code=self._lifecycle_code("worker_rollback"))
            coordinator.record_protocol_terminal(
                receipt=receipt,
                attempt_id=request.identity.attempt_id,
                owner_generation=request.identity.owner_generation,
            )
            await cleanup.settle(
                receipt=receipt,
                request=request,
                protocol_terminal=True,
                domain_retired=True,
                **self._native_cleanup_witness_arguments(),
            )
            await domain.settle_readiness(
                required=policy.effective_required,
                ready=False,
                code=self._lifecycle_code("worker_rollback_latched"),
            )
            await domain.issue_current(prior_receipt_fingerprint=receipt.fingerprint)
            self._status = self._attempt_status(
                code=self._lifecycle_code("worker_rollback_latched"),
                readiness="rolled_back",
                effective_owner="current",
            )
            return self._status

    async def recover(self) -> tuple[str, ...]:
        """Require the complete ordered durable recovery matrix."""
        async with self._operation_lock:
            if self._closed:
                raise self._lifecycle_error(
                    "closed", code=self._lifecycle_code("worker_closed")
                )
            if self._start_gate is not None:
                self._start_gate.close()
            self._require_selected_components()
            recovery = cast(_WorkerRecoveryPort, self._recovery)
            steps = await recovery.recover(
                receipt=cast(ProductWorkerActivationReceiptV1, self._receipt),
                request=cast(ManagedWorkerLaunchRequestV1, self._request),
            )
            if steps != _RECOVERY_STEPS:
                raise self._lifecycle_error(
                    "recovery_incomplete",
                    code=self._lifecycle_code("worker_recovery_incomplete"),
                )
            return steps

    async def close(self) -> None:
        """Settle this exact Product attempt without changing Product policy."""
        async with self._operation_lock:
            if self._closed:
                return
            if self._start_gate is not None:
                self._start_gate.close()
            if self._status.effective_owner != "hosting" or self._receipt is None:
                self._closed = True
                return
            self._require_selected_components()
            policy = cast(ProductWorkerActivationPolicyV1, self._policy)
            native_profile = cast(ProductWorkerNativeProfilePort, self._native_profile)
            if self._status.readiness == "ready":
                await self._close_ready_attempt()
            else:
                await native_profile.close()
            domain = cast(_WorkerDomainPort, self._domain)
            code = self._lifecycle_code("worker_session_closed")
            await domain.settle_readiness(
                required=policy.effective_required, ready=False, code=code
            )
            self._status = self._attempt_status(
                code=code,
                readiness="unavailable" if policy.effective_required else "degraded",
            )
            self._closed = True

    async def _close_ready_attempt(self) -> None:
        receipt = cast(ProductWorkerActivationReceiptV1, self._receipt)
        request = cast(ManagedWorkerLaunchRequestV1, self._request)
        domain = cast(_WorkerDomainPort, self._domain)
        coordinator = cast(ProductWorkerActivationCoordinator, self._coordinator)
        supervisor = cast(WorkerSupervisor, self._supervisor)
        native_profile = cast(ProductWorkerNativeProfilePort, self._native_profile)
        cleanup = cast(_WorkerCleanupPort, self._cleanup)
        await domain.fence_attempt(
            receipt_fingerprint=receipt.fingerprint,
            attempt_id=request.identity.attempt_id,
            owner_generation=request.identity.owner_generation,
        )
        await domain.revoke_and_drain(
            receipt_fingerprint=receipt.fingerprint,
            attempt_id=request.identity.attempt_id,
            owner_generation=request.identity.owner_generation,
        )
        coordinator.retire_exact(
            receipt=receipt,
            attempt_id=request.identity.attempt_id,
            owner_generation=request.identity.owner_generation,
        )
        try:
            await supervisor.shutdown(
                reason=self._lifecycle_code("product_session_close")
            )
        except asyncio.CancelledError:
            raise
        except BaseException:
            await supervisor.fence(
                code=self._lifecycle_code("worker_session_close_fenced")
            )
        coordinator.record_protocol_terminal(
            receipt=receipt,
            attempt_id=request.identity.attempt_id,
            owner_generation=request.identity.owner_generation,
        )
        await native_profile.close()
        await cleanup.settle(
            receipt=receipt,
            request=request,
            protocol_terminal=True,
            domain_retired=True,
            **self._native_cleanup_witness_arguments(),
        )

    async def _reclaim_failed_attempt(self, *, domain_publish_started: bool) -> None:
        receipt = cast(ProductWorkerActivationReceiptV1, self._receipt)
        request = cast(ManagedWorkerLaunchRequestV1, self._request)
        domain = cast(_WorkerDomainPort, self._domain)
        coordinator = cast(ProductWorkerActivationCoordinator, self._coordinator)
        supervisor = cast(WorkerSupervisor, self._supervisor)
        cleanup = cast(_WorkerCleanupPort, self._cleanup)
        with suppress(BaseException):
            await domain.fence_attempt(
                receipt_fingerprint=receipt.fingerprint,
                attempt_id=request.identity.attempt_id,
                owner_generation=request.identity.owner_generation,
            )
        if domain_publish_started:
            with suppress(BaseException):
                await domain.revoke_and_drain(
                    receipt_fingerprint=receipt.fingerprint,
                    attempt_id=request.identity.attempt_id,
                    owner_generation=request.identity.owner_generation,
                )
        with suppress(BaseException):
            coordinator.retire_exact(
                receipt=receipt,
                attempt_id=request.identity.attempt_id,
                owner_generation=request.identity.owner_generation,
            )
        with suppress(BaseException):
            await supervisor.fence(code=self._lifecycle_code("worker_start_failed"))
        with suppress(BaseException):
            coordinator.record_protocol_terminal(
                receipt=receipt,
                attempt_id=request.identity.attempt_id,
                owner_generation=request.identity.owner_generation,
            )
        with suppress(BaseException):
            await cleanup.settle(
                receipt=receipt,
                request=request,
                protocol_terminal=True,
                domain_retired=True,
                **self._native_cleanup_witness_arguments(),
            )

    def _native_cleanup_witness_arguments(self) -> dict[str, object]:
        native_profile = cast(ProductWorkerNativeProfilePort, self._native_profile)
        if native_profile.cleanup_contract_version == 1:
            return {}
        if native_profile.cleanup_contract_version != 2:
            raise self._lifecycle_error(
                "cleanup_contract",
                code=self._lifecycle_code("worker_cleanup_contract_unsupported"),
            )
        native_witness = native_profile.native_containment_settlement_witness()
        if native_witness is None:
            raise self._lifecycle_error(
                "native_settlement",
                code=self._lifecycle_code("worker_native_containment_unsettled"),
            )
        return {"native_containment_witness": native_witness}

    async def _settle_closed_decision(self, *, code: str) -> _StatusT:
        policy = cast(ProductWorkerActivationPolicyV1, self._policy)
        native_profile = cast(ProductWorkerNativeProfilePort, self._native_profile)
        reason, readiness = _unavailable_worker_attempt(policy.effective_required)
        stable_code = self._lifecycle_code(reason)
        domain = cast(_WorkerDomainPort, self._domain)
        await native_profile.close()
        await domain.settle_readiness(
            required=policy.effective_required, ready=False, code=code
        )
        self._status = self._attempt_status(code=stable_code, readiness=readiness)
        if policy.effective_required:
            raise self._lifecycle_error("required_rejected", code=stable_code)
        return self._status

    def _require_selected_components(self) -> None:
        components = (
            self._policy,
            self._receipt,
            self._coordinator,
            self._supervisor,
            self._request,
            self._session_port,
            self._native_profile,
            self._capability_binding,
            self._capability_authority_reader,
            self._domain,
            self._cleanup,
            self._recovery,
            self._host_identity,
            self._boot_identity,
        )
        if any((item is None for item in components)):
            raise self._lifecycle_error(
                "composition",
                code=self._lifecycle_code("worker_composition_incomplete"),
            )

    @classmethod
    def _lifecycle_code(cls, reason: str) -> str:
        return cls._lifecycle_code_prefix + reason

    @classmethod
    def _lifecycle_reason(cls, value: object) -> str:
        reason = f"worker_{value}" if isinstance(value, str) and value else "worker_activation_rejected"
        return cls._lifecycle_code(reason)

    @classmethod
    def _lifecycle_error(cls, message: str, *, code: str) -> RuntimeError:
        return cls._make_lifecycle_error(cls._lifecycle_messages[message], code=code)

    def _attempt_status(
        self,
        *,
        code: str,
        readiness: _WorkerReadiness,
        effective_owner: Literal["current", "hosting"] = "hosting",
    ) -> _StatusT:
        policy = cast(ProductWorkerActivationPolicyV1, self._policy)
        return _project_worker_attempt_status(
            self._status_type,
            code=code,
            readiness=readiness,
            policy=policy,
            receipt=cast(ProductWorkerActivationReceiptV1, self._receipt),
            request=cast(ManagedWorkerLaunchRequestV1, self._request),
            requested_owner=policy.requested_owner,
            effective_owner=effective_owner,
        )
