"""Coding SDK names for Harness Continuity."""

from loushang.harness.session._coding_continuity_lifetime import (
    CODING_CONTINUITY_IMPLEMENTATION,
    CODING_CONTINUITY_IMPLEMENTATION_VERSION,
    CODING_CONTINUITY_PROVIDER_ID,
    CODING_EXPERIENCE_ID,
    CodingContinuityActivationBridge,
    CodingContinuityComposition,
    CodingContinuityProvider,
    ConflictedContinuityTargetError,
    StaleContinuityTargetError,
    bind_coding_continuity,
    bind_coding_plugin_continuity,
    get_coding_continuity_composition,
    resolve_coding_continuity_history_source,
    shutdown_coding_continuity,
    supports_coding_continuity_secure_staging,
)
from loushang.harness.session._coding_continuity_lifetime import (
    CodingContinuityRuntimePort as CodingContinuityRuntimePort,
)
from loushang.harness.session._coding_continuity_lifetime import (
    CodingPreparedSessionOperation as CodingPreparedSessionOperation,
)
from loushang.harness.session._coding_continuity_lifetime import (
    _CodingContinuityBindingReservation as _CodingContinuityBindingReservation,
)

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
