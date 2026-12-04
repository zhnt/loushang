"""Installed, explicit, default-dark Coding AppHost native canary."""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from typing import cast

from loushang.apphost import (
    AppHostShutdownBudgetV1,
    ProfileRegistrationV1,
    SessionBindingKeyV1,
)
from loushang.apphost.catalog import _InstalledAdmissionSource
from loushang.apphost.integrations.session_product import (
    _CANARY_STABLE_CODE,
    _NativeCanaryReport,
    _NativeCanaryRequest,
    _run_ephemeral_resume,
    _run_native_canary_selection,
    _StaticOpenedCandidate,
    _StaticSessionCatalog,
)
from loushang.apphost.integrations.session_product import (
    AppHostCanaryOperation as CodingAppHostCanaryOperation,
)
from loushang.apphost.integrations.session_product import (
    AppHostCanaryState as CodingAppHostCanaryState,
)
from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.hosted._canary_control import (
    CodingAppHostCanaryControlError as CodingAppHostCanaryControlError,
)
from loushang.coding.hosted._canary_control import (
    CodingAppHostCanaryControlJournal,
    CodingAppHostCanaryControlSnapshotV1,
    default_coding_apphost_canary_control_path,
)
from loushang.coding.hosted._worker_canary import (
    CodingProductWorkerCanaryStatusV1,
)
from loushang.coding.hosted.composition import (
    CodingAppHostCompositionActivationV1,
    CodingAppHostCompositionRequestV1,
    CodingAppHostCompositionV1,
    CodingAppHostRollbackLatchV1,
    create_coding_apphost_composition,
)
from loushang.coding.hosted.product import (
    CodingAppHostProductBindingV1,
    CodingAppHostWorkerAttemptV1,
)
from loushang.harness.worker import ProductWorkerActivationPolicyV1
from loushang.harness.worker._product_attempt_lifecycle import (
    _NativeWorkerProbeAttempt,
    _NativeWorkerProbeRun,
)
from loushang.hosting import create_process_host
from loushang.hosting.process_probe import ProcessHostFactory

CODING_APPHOST_CANARY_REPORT_VERSION = 1
CODING_APPHOST_CANARY_TIMEOUT_SECONDS = 10.0
CODING_APPHOST_CANARY_MAX_PROTOCOL_BYTES = 128
CODING_APPHOST_CANARY_MAX_TRANSITIONS = 32

_PROTOCOL_PREFIX = b"loushang-apphost-canary/v1 "
_PROFILE_ID = "apphost-canary"
_COMPATIBILITY_ID = "coding-apphost-canary-v1"
_DIGESTS = {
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


class CodingAppHostCanaryError(RuntimeError):
    """Stable Product failure hidden behind the bounded canary report."""

    def __init__(self, *, code: str) -> None:
        if _CANARY_STABLE_CODE.fullmatch(code) is None:
            raise ValueError("Coding AppHost canary error code is invalid")
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class CodingAppHostCanaryRequestV1(_NativeCanaryRequest):
    """Explicit installed operation with Product-selected storage and cwd."""

    operation: CodingAppHostCanaryOperation
    control_path: Path | None = None
    timeout_seconds: float = CODING_APPHOST_CANARY_TIMEOUT_SECONDS

    _canary_label = "Coding AppHost canary"

    @staticmethod
    def _default_control_path() -> Path:
        return default_coding_apphost_canary_control_path()


@dataclass(frozen=True, slots=True)
class CodingAppHostCanaryReportV1(_NativeCanaryReport):
    """Closed, path-free and payload-free operational result."""

    operation: CodingAppHostCanaryOperation
    state: CodingAppHostCanaryState
    report_version: int = CODING_APPHOST_CANARY_REPORT_VERSION

    _canary_label = "Coding AppHost canary"
    _maximum_transitions = CODING_APPHOST_CANARY_MAX_TRANSITIONS
    _expected_report_version = CODING_APPHOST_CANARY_REPORT_VERSION


class _NativeCanaryAttempt(_NativeWorkerProbeAttempt[CodingProductWorkerCanaryStatusV1]):
    __slots__ = ()
    _status_type = CodingProductWorkerCanaryStatusV1
    _error_type = CodingAppHostCanaryError
    _error = staticmethod(lambda code: CodingAppHostCanaryError(code=code))
    _code_prefix = "coding_apphost_canary_"
    _module = "loushang.coding.hosted._canary_child"
    _line_prefix = _PROTOCOL_PREFIX
    _attempt_fingerprint_domain = b"loushang-apphost-canary-attempt/v1"

    def _ready_status(
        self, status: CodingProductWorkerCanaryStatusV1, code: str,
    ) -> CodingProductWorkerCanaryStatusV1:
        return replace(status, code=code, readiness="ready")


class _AttemptFactory(_NativeWorkerProbeRun[_NativeCanaryAttempt, CodingAppHostCanaryReportV1]):
    __slots__ = ()
    _attempt_type = _NativeCanaryAttempt
    _report = staticmethod(CodingAppHostCanaryReportV1)

    def create_attempt(
        self,
        *,
        binding_key: SessionBindingKeyV1,
        opaque_session_binding: object,
    ) -> CodingAppHostWorkerAttemptV1:
        return self.bind_attempt(
            admit_candidate=lambda: isinstance(opaque_session_binding, _StaticOpenedCandidate),
            policy=lambda: _worker_policy(
                binding_key=binding_key, selection_generation=self._selection_generation,
            ),
        )


class _RollbackControl:
    __slots__ = ("_journal",)

    def __init__(self, journal: CodingAppHostCanaryControlJournal) -> None:
        self._journal = journal

    async def latch_future_attempts(self) -> CodingAppHostRollbackLatchV1:
        snapshot = self._journal.rollback(operation_id=token_hex(16))
        return CodingAppHostRollbackLatchV1(
            selection_generation=snapshot.selection_generation,
            active_attempt_fingerprints=(),
        )


async def run_coding_apphost_canary(
    request: CodingAppHostCanaryRequestV1,
    *,
    process_host_factory: ProcessHostFactory = create_process_host,
) -> CodingAppHostCanaryReportV1:
    """Execute one explicit control operation or settled native canary run."""

    if type(request) is not CodingAppHostCanaryRequestV1:
        raise TypeError("Coding AppHost canary request is invalid")
    journal = CodingAppHostCanaryControlJournal(cast(Path, request.control_path))
    return await _run_native_canary_selection(
        request, journal, report=CodingAppHostCanaryReportV1,
        code_prefix="coding_apphost_canary_",
        run_admitted=lambda control: _run_native_canary(
            request, control=control, journal=journal, process_host_factory=process_host_factory,
        ),
    )


async def _run_native_canary(
    request: CodingAppHostCanaryRequestV1,
    *,
    control: CodingAppHostCanaryControlSnapshotV1,
    journal: CodingAppHostCanaryControlJournal,
    process_host_factory: ProcessHostFactory,
) -> CodingAppHostCanaryReportV1:
    attempts = _AttemptFactory(
        selection_generation=control.selection_generation,
        cwd=request.cwd,
        timeout_seconds=request.timeout_seconds,
        process_host_factory=process_host_factory,
        max_output_bytes=CODING_APPHOST_CANARY_MAX_PROTOCOL_BYTES,
        max_transitions=CODING_APPHOST_CANARY_MAX_TRANSITIONS,
    )

    async def compose(
        generation_id: str,
        sessions: _StaticSessionCatalog,
        admission: _InstalledAdmissionSource,
        profile: ProfileRegistrationV1,
    ) -> CodingAppHostCompositionV1:
        return await create_coding_apphost_composition(
            CodingAppHostCompositionRequestV1(
                activation=CodingAppHostCompositionActivationV1(),
                generation_id=generation_id,
                product_version="g10-canary-v1",
                compatibility_id=_COMPATIBILITY_ID,
                product_admission_source=admission,
                candidate_validator=sessions,
                attempt_factory=attempts,
                profiles=(profile,),
                sessions=sessions,
                rollback_control=_RollbackControl(journal),
                shutdown_budget=AppHostShutdownBudgetV1(5.0, 2.0),
            )
        )

    return await _run_ephemeral_resume(
        compose,
        product_id=CODING_PRODUCT_ID,
        compatibility_id=_COMPATIBILITY_ID,
        provider_id="g10-ephemeral",
        locator_revision=_DIGESTS["locator"],
        generation_prefix="g10-",
        profile_id=_PROFILE_ID,
        profile_version="1.0",
        candidate_error=lambda reason: CodingAppHostCanaryError(
            code=f"coding_apphost_canary_{reason}"
        ),
        binding_type=CodingAppHostProductBindingV1,
        invalid_binding=lambda: CodingAppHostCanaryError(
            code="coding_apphost_canary_binding_invalid"
        ),
        complete=attempts.complete,
        failed=attempts.failed,
        cleanup_failure=attempts.cleanup_failure,
    )


def _worker_policy(
    *,
    binding_key: SessionBindingKeyV1,
    selection_generation: int,
) -> ProductWorkerActivationPolicyV1:
    return ProductWorkerActivationPolicyV1(
        product_id=CODING_PRODUCT_ID,
        product_runtime_id=f"g10-runtime-{binding_key.session_id}",
        product_scope_id=f"g10.session.{binding_key.session_id}",
        session_id=binding_key.session_id,
        session_route="selected",
        selected_locator_fingerprint=_DIGESTS["locator"],
        selected_locator_revision=_DIGESTS["locator"],
        plugin_id="apphost-canary",
        plugin_revision_digest=_DIGESTS["plugin"],
        contribution_id="native-probe",
        reservation_fingerprint=_DIGESTS["reservation"],
        declaration_fingerprint=_DIGESTS["declaration"],
        worker_configuration_fingerprint=_DIGESTS["configuration"],
        declared_required=True,
        effective_required=True,
        enabled=True,
        allowed_product_ids=(CODING_PRODUCT_ID,),
        allowed_contribution_ids=("native-probe",),
        requested_owner="hosting",
        owner_selection_generation=selection_generation,
        no_fallback=True,
        native_profile_id="native-canary-v1",
        native_profile_catalog_revision="g10-native-catalog-v1",
        allowed_native_profile_ids=("native-canary-v1",),
        expected_native_policy_closure_fingerprint=_DIGESTS["native-policy"],
        product_policy_revision=f"g10-control-{selection_generation}",
        kill_switch_generation=max(0, selection_generation - 1),
    )


__all__ = [
    "CODING_APPHOST_CANARY_MAX_PROTOCOL_BYTES",
    "CODING_APPHOST_CANARY_MAX_TRANSITIONS",
    "CODING_APPHOST_CANARY_REPORT_VERSION",
    "CODING_APPHOST_CANARY_TIMEOUT_SECONDS",
    "CodingAppHostCanaryError",
    "CodingAppHostCanaryReportV1",
    "CodingAppHostCanaryRequestV1",
    "run_coding_apphost_canary",
]
