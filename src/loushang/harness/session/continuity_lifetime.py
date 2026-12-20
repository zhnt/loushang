"""Public Coding Continuity composition and lifecycle contracts."""

from __future__ import annotations

from loushang.harness.session._coding_continuity_lifetime import (
    CODING_EXPERIENCE_ID,
    CodingContinuityBootstrapError,
    CodingContinuityBootstrapStatus,
    CodingContinuityStateLayout,
    _continuity_lifecycle_error,
    bind_coding_continuity,
    get_coding_configured_continuity_composition,
    get_coding_continuity_bootstrap_status,
    resolve_coding_continuity_state_layout,
    shutdown_coding_continuity,
)

__all__ = [
    "CODING_EXPERIENCE_ID",
    "CodingContinuityBootstrapError",
    "CodingContinuityBootstrapStatus",
    "CodingContinuityStateLayout",
    "_continuity_lifecycle_error",
    "bind_coding_continuity",
    "get_coding_configured_continuity_composition",
    "get_coding_continuity_bootstrap_status",
    "resolve_coding_continuity_state_layout",
    "shutdown_coding_continuity",
]
