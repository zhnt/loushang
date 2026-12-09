"""Installed, explicit, default-dark Coding AppHost native canary."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.apphost import (
    AppHostShutdownBudgetV1,
    ProfileRegistrationV1,
)
from loushang.apphost.catalog import _InstalledAdmissionSource
from loushang.apphost.integrations._coding_explicit_composition import (
    CodingAppHostCompositionActivationV1,
    CodingAppHostCompositionRequestV1,
    CodingAppHostCompositionV1,
    CodingAppHostRollbackControlV1,
    create_coding_apphost_composition,
)
from loushang.apphost.integrations._coding_explicit_product import (
    CodingAppHostProductBindingV1,
)
from loushang.apphost.integrations._explicit_canary_state import (
    CodingAppHostCanaryControlError as CodingAppHostCanaryControlError,
)
from loushang.apphost.integrations._explicit_canary_state import (
    CodingAppHostCanaryControlJournal,
    CodingAppHostRollbackLatchV1,
    default_coding_apphost_canary_control_path,
)
from loushang.apphost.integrations.session_product import (
    _CANARY_STABLE_CODE,
    ProcessHostFactory,
    _NativeCanaryAttempts,
    _NativeCanaryReport,
    _NativeCanaryRequest,
    _run_native_canary_selection,
    _StaticSessionCatalog,
)
from loushang.apphost.integrations.session_product import (
    AppHostCanaryOperation as CodingAppHostCanaryOperation,
)
from loushang.apphost.integrations.session_product import (
    AppHostCanaryState as CodingAppHostCanaryState,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker._coding_canary_status import (
    CodingProductWorkerCanaryStatusV1,
)
from loushang.harness.worker._product_attempt_lifecycle import (
    _NativeWorkerProbeAttempt,
)

CODING_PRODUCT_ID = "coding"

CODING_APPHOST_CANARY_REPORT_VERSION = 1
CODING_APPHOST_CANARY_TIMEOUT_SECONDS = 10.0
CODING_APPHOST_CANARY_MAX_PROTOCOL_BYTES = 128
CODING_APPHOST_CANARY_MAX_TRANSITIONS = 32

_PROFILE_ID = "apphost-canary"
_COMPATIBILITY_ID = "coding-apphost-canary-v1"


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
    _attempt_fingerprint_domain = b"loushang-apphost-canary-attempt/v1"


async def run_explicit_coding_canary(
    request: CodingAppHostCanaryRequestV1,
    *,
    process_host_factory: ProcessHostFactory,
) -> CodingAppHostCanaryReportV1:
    """Execute one explicit control operation or settled native canary run."""

    async def compose(
        attempts: _NativeCanaryAttempts[_NativeCanaryAttempt, CodingAppHostCanaryReportV1],
        rollback_control: CodingAppHostRollbackControlV1,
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
                rollback_control=rollback_control,
                shutdown_budget=AppHostShutdownBudgetV1(5.0, 2.0),
            )
        )

    return await _run_native_canary_selection(
        request,
        request_type=CodingAppHostCanaryRequestV1,
        open_journal=CodingAppHostCanaryControlJournal,
        report=CodingAppHostCanaryReportV1,
        code_prefix="coding_apphost_canary_",
        attempt_type=_NativeCanaryAttempt,
        process_host_factory=process_host_factory,
        max_output_bytes=CODING_APPHOST_CANARY_MAX_PROTOCOL_BYTES,
        max_transitions=CODING_APPHOST_CANARY_MAX_TRANSITIONS,
        make_rollback_latch=CodingAppHostRollbackLatchV1,
        compose=compose,
        product_id=CODING_PRODUCT_ID,
        compatibility_id=_COMPATIBILITY_ID,
        provider_id="g10-ephemeral",
        generation_prefix="g10-",
        profile_id=_PROFILE_ID,
        profile_version="1.0",
        binding_type=CodingAppHostProductBindingV1,
        error=lambda code: CodingAppHostCanaryError(code=code),
    )


async def run_installed_coding_canary(
    request: CodingAppHostCanaryRequestV1,
) -> CodingAppHostCanaryReportV1:
    """Choose the original process host for the installed explicit command."""
    from loushang.hosting import create_process_host

    return await run_explicit_coding_canary(request, process_host_factory=create_process_host)


__all__ = [
    "CODING_APPHOST_CANARY_MAX_PROTOCOL_BYTES",
    "CODING_APPHOST_CANARY_MAX_TRANSITIONS",
    "CODING_APPHOST_CANARY_REPORT_VERSION",
    "CODING_APPHOST_CANARY_TIMEOUT_SECONDS",
    "CodingAppHostCanaryError",
    "CodingAppHostCanaryReportV1",
    "CodingAppHostCanaryRequestV1",
]


_seen: set[int] = set()
for _value in (
    CodingAppHostCanaryError,
    CodingAppHostCanaryRequestV1,
    CodingAppHostCanaryReportV1,
):
    _restore_identity(_value, __name__, "loushang.coding.apphost_canary", _seen)
