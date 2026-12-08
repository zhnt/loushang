"""Owned Continuity binding, portable restore staging, and startup evidence."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Literal, Protocol

from loushang.foundation.platform_paths import PlatformPaths, resolve_platform_paths
from loushang.harness.continuity import ExperienceDescriptor
from loushang.harness.continuity._binding_lifetime import (
    ContinuityBindingProfile,
    _ContinuityBindingReservationLifetime,
    _ContinuityBootstrapError,
    _ContinuityBootstrapStatus,
    _ContinuityCompositionLifetime,
)
from loushang.harness.continuity._payload_staging import _ContinuityPayloadStaging
from loushang.harness.continuity.provider import ContinuityProvider
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.session._coding_resume_history import (
    CodingResumeRecentPage,
    read_coding_resume_header,
    read_coding_resume_recent_page,
    read_coding_resume_snapshot,
)
from loushang.harness.session._continuity_index import (
    _IndexedSessionContinuity,
    _IndexedSessionRuntime,
    _PreparedIndexedSession,
    _StagedSessionContinuityActivation,
)
from loushang.harness.session.plugin_lifecycle._continuity_installed_plugins import (
    InstalledContinuityStateLayout,
)

CODING_CONTINUITY_PROVIDER_ID = "coding.sessions"
CODING_CONTINUITY_IMPLEMENTATION = "coding.session_continuity"
CODING_CONTINUITY_IMPLEMENTATION_VERSION = 1
CODING_EXPERIENCE_ID = "coding"

_MAX_CODING_CONTINUITY_IMPORT_BYTES = 64 * 1024 * 1024
_CONTINUITY_PAYLOAD_STAGING = _ContinuityPayloadStaging(label="Coding continuity")
_RUNTIME_BINDING_ATTRIBUTE = "_loushang_coding_continuity"


_MAX_PREVIEW_CACHE = 256
_INDEX_REQUIRES_MESSAGES = True


class StaleContinuityTargetError(RuntimeError):
    """Raised when a selected summary no longer matches transcript authority."""


class ConflictedContinuityTargetError(RuntimeError):
    """Raised when one Session identity has different discovered authorities."""


class _CodingIndexedSessionContinuity(_IndexedSessionContinuity):
    """Observe indexed Coding history with the canonical retained transcript readers."""

    _provider_id = CODING_CONTINUITY_PROVIDER_ID
    _domain_id = "coding"
    _conflicted_target_error = ConflictedContinuityTargetError
    _product_label = "Coding"
    _max_preview_cache = _MAX_PREVIEW_CACHE
    _requires_messages = _INDEX_REQUIRES_MESSAGES
    _stale_target_error = StaleContinuityTargetError
    _preview_history_bytes = 1024 * 1024
    _preview_recent_type = CodingResumeRecentPage
    _read_preview_header = staticmethod(read_coding_resume_header)
    _read_preview_snapshot = staticmethod(read_coding_resume_snapshot)
    _read_preview_recent = staticmethod(read_coding_resume_recent_page)

class CodingContinuityRuntimePort(_IndexedSessionRuntime, Protocol):
    async def prepare_restore_session_operation(
        self,
        session_id: str | Path,
        *,
        fallback_cwd: str | Path | None = None,
        missing_cwd: str = "error",
    ) -> CodingPreparedSessionOperation: ...


class CodingPreparedSessionOperation(_PreparedIndexedSession, Protocol):
    pass



class CodingContinuityActivationBridge(_StagedSessionContinuityActivation):
    """Bind portable Continuity imports to the Coding runtime profile."""

    _payload_staging = _CONTINUITY_PAYLOAD_STAGING
    _maximum_import_bytes = _MAX_CODING_CONTINUITY_IMPORT_BYTES
    _settlement_error_label = "Coding prepared Session"

    def __init__(
        self,
        runtime: CodingContinuityRuntimePort,
        *,
        temporary_root: str | Path | None = None,
        fallback_cwd: str | Path | None = None,
        max_bytes: int = _MAX_CODING_CONTINUITY_IMPORT_BYTES,
    ) -> None:
        super().__init__(
            runtime,
            temporary_root=temporary_root,
            fallback_cwd=fallback_cwd,
            max_bytes=max_bytes,
        )


@dataclass
class CodingContinuityComposition(_ContinuityCompositionLifetime):
    """Coding's concrete Continuity binding and shutdown state."""

    __annotations__ = _ContinuityCompositionLifetime.__annotations__.copy()


@dataclass
class _CodingContinuityBindingReservation(_ContinuityBindingReservationLifetime):
    __annotations__ = _ContinuityBindingReservationLifetime.__annotations__.copy()
    _base_cleanup_code: ClassVar[str] = "coding_continuity_base_cleanup_retryable"


def make_coding_continuity_binding(
    create_provider: Callable[[object | None, str | Path | None, bool], ContinuityProvider],
) -> ContinuityBindingProfile[CodingContinuityComposition]:
    return ContinuityBindingProfile(
        product_id=CODING_EXPERIENCE_ID,
        implementation=CODING_CONTINUITY_IMPLEMENTATION,
        implementation_version=CODING_CONTINUITY_IMPLEMENTATION_VERSION,
        create_provider=create_provider,
        describe_experience=lambda: ExperienceDescriptor(
            experience_id=CODING_EXPERIENCE_ID,
            label="Coding",
            domain_ids=("coding",),
            default_domain_id="coding",
        ),
        binding_attribute=_RUNTIME_BINDING_ATTRIBUTE,
        composition_type=CodingContinuityComposition,
        create_composition=CodingContinuityComposition,
        reservation_type=_CodingContinuityBindingReservation,
        label="Coding continuity",
        cleanup_error_code="coding_continuity_binding_cleanup_retryable",
        direct_extension_error="Coding continuity does not admit direct extension layers",
    )


def supports_coding_continuity_secure_staging() -> bool:
    """Report whether portable Plugin payloads can be staged safely."""

    return _CONTINUITY_PAYLOAD_STAGING.supports_directory_handles()


_BOOTSTRAP_STATUS_ATTRIBUTE = "_loushang_coding_continuity_bootstrap_status"
_CONTINUITY_ALREADY_BOUND = "coding_continuity_composition_already_bound"
_LAST_READY_STATUS_ATTRIBUTE = "_loushang_coding_continuity_bootstrap_last_ready_status"
_STATE_PERMISSIONS_FAILED = "coding_continuity_state_permissions_failed"


class CodingContinuityBootstrapError(_ContinuityBootstrapError):
    """Stable, redacted failure before a configured Hub is published."""

    _product_label = "Coding"


CodingContinuityBootstrapState = Literal["idle", "ready", "failed"]


@dataclass(frozen=True, slots=True)
class CodingContinuityBootstrapStatus(_ContinuityBootstrapStatus):
    """Finite operational projection; it intentionally contains no source path."""

    _public_error = CodingContinuityBootstrapError
    _already_bound_code = _CONTINUITY_ALREADY_BOUND
    _status_attribute = _BOOTSTRAP_STATUS_ATTRIBUTE
    _last_ready_attribute = _LAST_READY_STATUS_ATTRIBUTE
    _product_label = "Coding"
    _ready_code = "coding_continuity_ready"
    _failure_code = "coding_continuity_bootstrap_failed"

    state: CodingContinuityBootstrapState = "idle"
    code: str = "coding_continuity_not_started"


@dataclass(frozen=True, slots=True)
class CodingContinuityStateLayout(InstalledContinuityStateLayout):
    """Canonical durable Product paths for one workspace continuity scope."""

    __annotations__ = InstalledContinuityStateLayout.__annotations__.copy()
    _public_error = CodingContinuityBootstrapError
    _state_error = _STATE_PERMISSIONS_FAILED
    _temporary_error = "coding_continuity_temporary_permissions_failed"


def resolve_coding_continuity_state_layout(
    cwd: str | Path,
    *,
    platform_paths: PlatformPaths | None = None,
) -> CodingContinuityStateLayout:
    """Resolve the workspace's Continuity state from its Package lifecycle layout."""
    paths = platform_paths or resolve_platform_paths()
    lifecycle = resolve_coding_plugin_lifecycle_state_layout(cwd, platform_paths=paths)
    return CodingContinuityStateLayout.from_lifecycle(lifecycle, paths)


def _continuity_lifecycle_error(
    reason: str, *, retryable: bool = True
) -> CodingContinuityBootstrapError:
    return CodingContinuityBootstrapError(
        code=f"coding_continuity_{reason}", retryable=retryable
    )


def get_coding_continuity_bootstrap_status(
    runtime: object,
) -> CodingContinuityBootstrapStatus:
    status = CodingContinuityBootstrapStatus._current_status(runtime)
    return status if status is not None else CodingContinuityBootstrapStatus()


_seen: set[int] = set()
for _value in (
    StaleContinuityTargetError,
    ConflictedContinuityTargetError,
    CodingContinuityRuntimePort,
    CodingPreparedSessionOperation,
    CodingContinuityActivationBridge,
    CodingContinuityComposition,
    _CodingContinuityBindingReservation,
    supports_coding_continuity_secure_staging,
):
    _restore_identity(_value, __name__, "loushang.coding.continuity", _seen)


_seen_bootstrap_exports: set[int] = set()
for _bootstrap_export in (
    CodingContinuityBootstrapError,
    CodingContinuityBootstrapStatus,
    CodingContinuityStateLayout,
    get_coding_continuity_bootstrap_status,
    resolve_coding_continuity_state_layout,
):
    _restore_identity(
        _bootstrap_export, __name__, "loushang.coding.continuity_bootstrap", _seen_bootstrap_exports
    )
