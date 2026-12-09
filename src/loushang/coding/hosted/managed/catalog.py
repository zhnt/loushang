"""Coding's shared-store catalog; discovery scopes are views, not stores.

Explicit composition only: the caller supplies an admitted canonical Session
root and workspace. Construction and discovery create no directories. An
explicit first-initialization grant permits the original transcript writer to
prepare a new root; this module resolves no defaults and does not change
Embedded writer behavior.
"""

from __future__ import annotations

from loushang.apphost.integrations._canonical_transcript_catalog import (
    _CanonicalTranscriptCandidate,
    _ManagedCanonicalTranscriptCatalogMethods,
)
from loushang.coding.hosted.catalog import (
    CodingHostedScopeV1,
    CodingHostedSessionCatalogV1,
    _CodingHostedCandidateBinding,
    _Record,
    _scope_fingerprint,
)
from loushang.harness.runtime import ResolvedRuntimeProfile, RuntimeProfileBinding

_MAX_STORE_OBSERVATIONS = 8


class CodingManagedSessionCatalogV1(
    _ManagedCanonicalTranscriptCatalogMethods[
        _Record, _CanonicalTranscriptCandidate[_Record, _CodingHostedCandidateBinding],
        ResolvedRuntimeProfile, RuntimeProfileBinding,
    ],
    CodingHostedSessionCatalogV1,
):
    """Reuse the existing owned lifecycle for two views of one physical root."""

    _managed_continuity_domain = "coding.managed.continuity/v1"
    _managed_scope_factory = staticmethod(CodingHostedScopeV1)
    _managed_legacy_fingerprint = staticmethod(_scope_fingerprint)

    def _maximum_store_observations(self) -> int:
        return _MAX_STORE_OBSERVATIONS

__all__ = ["CodingManagedSessionCatalogV1"]
