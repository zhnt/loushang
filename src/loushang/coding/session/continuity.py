"""Coding's Product adapter for the Harness Continuity contracts."""

from __future__ import annotations

import os as os  # Original module binding for staging fault injection.
from collections.abc import Callable, Iterable, Mapping
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING
from typing import ClassVar as ClassVar

from loushang.foundation.platform_paths import (
    resolve_platform_paths as resolve_platform_paths,
)
from loushang.harness.capabilities.owner_component_host import (
    CapabilityOwnerComponentHost,
)
from loushang.harness.continuity import (
    ContinuityDeletionRecoveryAuthority,
    ContinuityProviderDescriptor,
    ContinuityTarget,
)
from loushang.harness.continuity import (
    ContinuityHub as ContinuityHub,
)
from loushang.harness.continuity._payload_staging import (
    _PrivateContinuityPayload as _PrivateContinuityPayload,
)
from loushang.harness.continuity.plugin_runtime import (
    ContinuityPluginGeneration as ContinuityPluginGeneration,
)
from loushang.harness.continuity.plugin_runtime import (
    ContinuityPluginGenerationAuthority as ContinuityPluginGenerationAuthority,
)
from loushang.harness.continuity.plugin_runtime import (
    ContinuityPluginInstanceFamilyAuthority,
    ResolvedContinuityPluginSelection,
)
from loushang.harness.continuity.plugin_runtime import (
    ContinuityPluginLifecycleError as ContinuityPluginLifecycleError,
)
from loushang.harness.continuity.plugin_runtime import (
    ContinuityPluginPendingCleanup as ContinuityPluginPendingCleanup,
)
from loushang.harness.continuity.plugin_runtime import (
    ContinuityPluginPublication as ContinuityPluginPublication,
)
from loushang.harness.runtime import (
    RuntimeCapabilityImplementation,
    RuntimeProfileLayer,
    RuntimeProfileLayerGrant,
)
from loushang.harness.session._coding_continuity_lifetime import (
    _CONTINUITY_PAYLOAD_STAGING as _CONTINUITY_PAYLOAD_STAGING,
)
from loushang.harness.session._coding_continuity_lifetime import (
    CODING_CONTINUITY_IMPLEMENTATION,
    CODING_CONTINUITY_IMPLEMENTATION_VERSION,
    CODING_CONTINUITY_PROVIDER_ID,
    CODING_EXPERIENCE_ID,
    CodingContinuityActivationBridge,
    CodingContinuityComposition,
    CodingContinuityRuntimePort,
    make_coding_continuity_binding,
    supports_coding_continuity_secure_staging,
)
from loushang.harness.session._coding_continuity_lifetime import (
    CodingPreparedSessionOperation as CodingPreparedSessionOperation,
)
from loushang.harness.session._coding_continuity_lifetime import (
    _CodingContinuityBindingReservation as _CodingContinuityBindingReservation,
)
from loushang.harness.session._coding_resume_history import CodingResumeRecentPage
from loushang.harness.session._coding_resume_history import (
    read_coding_resume_header as read_coding_resume_header,
)
from loushang.harness.session._coding_resume_history import (
    read_coding_resume_recent_page as read_coding_resume_recent_page,
)
from loushang.harness.session._coding_resume_history import (
    read_coding_resume_snapshot as read_coding_resume_snapshot,
)
from loushang.harness.session._continuity_index import (
    _IndexedSessionContinuity,
)

if TYPE_CHECKING:
    from loushang.coding.runtime.agent_session_runtime import AgentSessionRuntime


_MAX_PREVIEW_CACHE = 256
_INDEX_REQUIRES_MESSAGES = True
_INDEX_STATUS_DIAGNOSTICS = {
    "expired": (
        "coding_continuity_snapshot_expired",
        "The Coding session index traversal expired; restart search.",
    ),
    "bounded": (
        "coding_continuity_bounded_catalog",
        "Showing recent Coding sessions from bounded transcript previews.",
    ),
    "unavailable": (
        "coding_continuity_index_not_ready",
        "Coding session history is being indexed.",
    ),
}


class StaleContinuityTargetError(RuntimeError):
    """Raised when a selected summary no longer matches transcript authority."""


class ConflictedContinuityTargetError(RuntimeError):
    """Raised when one Session identity has different discovered authorities."""


class CodingContinuityProvider(_IndexedSessionContinuity):
    """Adapt Agent transcript summaries without leaking Coding UI or Git facts."""

    _provider_id = CODING_CONTINUITY_PROVIDER_ID
    _domain_id = "coding"
    _conflicted_target_error = ConflictedContinuityTargetError
    _product_label = "Coding"
    _max_preview_cache = _MAX_PREVIEW_CACHE
    _requires_messages = _INDEX_REQUIRES_MESSAGES
    _stale_target_error = StaleContinuityTargetError
    _index_status_diagnostics = _INDEX_STATUS_DIAGNOSTICS
    _preview_history_bytes = 1024 * 1024
    _preview_recent_type = CodingResumeRecentPage
    _read_preview_header = staticmethod(lambda path: read_coding_resume_header(path))
    _read_preview_snapshot = staticmethod(lambda path, *, max_bytes: read_coding_resume_snapshot(path, max_bytes=max_bytes))
    _read_preview_recent = staticmethod(lambda path: read_coding_resume_recent_page(path))

    def __init__(
        self,
        runtime: CodingContinuityRuntimePort,
        *,
        cwd: str | Path | None = None,
        all_sessions: bool = False,
    ) -> None:
        super().__init__(
            runtime,
            cwd=cwd,
            all_sessions=all_sessions,
        )

    @property
    def descriptor(self) -> ContinuityProviderDescriptor:
        return ContinuityProviderDescriptor(
            provider_id=CODING_CONTINUITY_PROVIDER_ID,
            experience_id=CODING_EXPERIENCE_ID,
            domain_ids=("coding",),
            primary_domain_id="coding",
            label="Coding sessions",
            supported_sorts=("updated", "created"),
            supports_startup=True,
            supports_in_place=True,
            implementation_version=CODING_CONTINUITY_IMPLEMENTATION_VERSION,
            profile_version=1,
        )

    @staticmethod
    def _preview_runtime_type() -> type[AgentSessionRuntime]:
        from loushang.coding.runtime.agent_session_runtime import AgentSessionRuntime

        return AgentSessionRuntime


async def resolve_coding_continuity_history_source(
    composition: CodingContinuityComposition,
    target: ContinuityTarget,
) -> str | Path:
    """Resolve an admitted native Coding target for history-first Resume."""

    return await CodingContinuityProvider.resolve_bound_history_source(
        composition, target, composition_type=CodingContinuityComposition,
    )


_CONTINUITY_BINDING = make_coding_continuity_binding(
    lambda context, cwd, all_sessions: CodingContinuityProvider(
        _require_runtime(context), cwd=cwd, all_sessions=all_sessions,
    ),
)


def bind_coding_continuity(
    runtime: CodingContinuityRuntimePort,
    *,
    cwd: str | Path | None = None,
    all_sessions: bool = False,
    layers: Iterable[RuntimeProfileLayer] = (),
    grants: Iterable[RuntimeProfileLayerGrant] = (),
    implementations: Iterable[RuntimeCapabilityImplementation] = (),
) -> CodingContinuityComposition:
    """Bind Product/OEM continuity packs once for one Coding runtime."""

    return _CONTINUITY_BINDING.bind_base(
        runtime, cwd=cwd, all_sessions=all_sessions,
        layers=layers, grants=grants, implementations=implementations,
    )


async def bind_coding_plugin_continuity(
    runtime: CodingContinuityRuntimePort,
    *,
    resolved_plugins: ResolvedContinuityPluginSelection,
    component_host: CapabilityOwnerComponentHost,
    activation_decision_ids: Mapping[str, str],
    instance_family_authority: ContinuityPluginInstanceFamilyAuthority,
    runtime_id: str,
    deletion_authority: ContinuityDeletionRecoveryAuthority | None = None,
    owned_cleanup: Callable[[], None] | None = None,
    cwd: str | Path | None = None,
    all_sessions: bool = False,
    temporary_root: str | Path | None = None,
    fallback_cwd: str | Path | None = None,
    layers: Iterable[RuntimeProfileLayer] = (),
    grants: Iterable[RuntimeProfileLayerGrant] = (),
    implementations: Iterable[RuntimeCapabilityImplementation] = (),
) -> CodingContinuityComposition:
    """Bind Coding's canonical Provider with one approved Plugin generation."""

    return await _CONTINUITY_BINDING.bind_plugins(
        runtime,
        runtime_id=runtime_id,
        resolved_plugins=resolved_plugins,
        component_host=component_host,
        activation_decision_ids=activation_decision_ids,
        instance_family_authority=instance_family_authority,
        deletion_authority=deletion_authority,
        create_activation_bridge=partial(
            CodingContinuityActivationBridge,
            runtime,
            temporary_root=temporary_root,
            fallback_cwd=fallback_cwd,
        ),
        owned_cleanup=owned_cleanup, cwd=cwd, all_sessions=all_sessions,
        layers=layers, grants=grants, implementations=implementations,
    )


async def shutdown_coding_continuity(runtime: object) -> None:
    await _CONTINUITY_BINDING.shutdown(runtime)


def get_coding_continuity_composition(
    runtime: object,
) -> CodingContinuityComposition | None:
    """Return the process-sealed composition without recomposing another scope."""
    return _CONTINUITY_BINDING.get(runtime)


def _require_runtime(value: object | None) -> CodingContinuityRuntimePort:
    if value is None:
        raise TypeError("Coding continuity requires a Product session runtime")
    return value  # type: ignore[return-value]


__all__ = [
    "CODING_CONTINUITY_IMPLEMENTATION",
    "CODING_CONTINUITY_IMPLEMENTATION_VERSION",
    "CODING_CONTINUITY_PROVIDER_ID",
    "CODING_EXPERIENCE_ID",
    "CodingContinuityComposition",
    "CodingContinuityActivationBridge",
    "CodingContinuityProvider",
    "ConflictedContinuityTargetError",
    "StaleContinuityTargetError",
    "bind_coding_continuity",
    "bind_coding_plugin_continuity",
    "get_coding_continuity_composition",
    "resolve_coding_continuity_history_source",
    "shutdown_coding_continuity",
    "supports_coding_continuity_secure_staging",
]
