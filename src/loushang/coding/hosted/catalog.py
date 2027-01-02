"""Coding canonical Session owner for explicitly admitted hosted scopes.

Identity and create-idempotency facts live in the real transcript header, not
in a parallel Session index. Candidate tokens never supply filesystem paths.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path
from secrets import token_hex
from typing import Self

from loushang.apphost import SessionCreateIntentV1, SessionCreateRequestV1
from loushang.apphost.integrations._canonical_transcript_catalog import (
    _CanonicalTranscriptCandidate,
    _HostedOwnedTranscript,
)
from loushang.apphost.integrations._coding_hosted_history import (
    CodingHostedCandidateBindingV1,
    CodingHostedCandidateValidatorV1,
    CodingHostedHistoryCandidateBindingV1,
    CodingHostedResumeSourceV1,
    _CodingHostedHistoryCatalog,
)
from loushang.apphost.integrations._coding_hosted_identity import (
    _HOSTED_IDENTITY,
    CODING_HOSTED_COMPATIBILITY_ID,
    CodingHostedCatalogError,
    CodingHostedScopeV1,
    _Record,
    _session_path,
)

# AppHost preserves this function's original module for existing pickles.
from loushang.apphost.integrations._coding_hosted_identity import (
    _scope_fingerprint as _scope_fingerprint,
)
from loushang.coding.composition.provenance import composition_header_metadata
from loushang.coding.composition.sets import (
    DEFAULT_CODING_COMPOSITION_SET,
    CodingCompositionSetPlan,
    resolve_coding_composition_set,
)
from loushang.coding.session.manager import (
    CODING_SESSION_TRANSCRIPT_FACTORY,
    SessionManager,
)
from loushang.foundation.json import JSONValue
from loushang.harness.conversation import ConversationHeader
from loushang.harness.runtime import ResolvedRuntimeProfile, RuntimeProfileBinding
from loushang.harness.session.composition_evidence import (
    read_coding_composition_provenance,
)
from loushang.harness.transcript import (
    AgentTranscriptSessionFactory,
)
from loushang.harnesswork.integrations.goal_store import is_goal_journal_filename

_HOSTED_FACTORY = CODING_SESSION_TRANSCRIPT_FACTORY._for_layout(
    session_file_factory=_session_path,
)


class _HostedTranscript(SessionManager):
    @classmethod
    def _session_factory(
        cls,
    ) -> AgentTranscriptSessionFactory[ResolvedRuntimeProfile, RuntimeProfileBinding]:
        return _HOSTED_FACTORY


class _OwnedHostedTranscript(_HostedOwnedTranscript, SessionManager):
    _hosted_catalog_error = CodingHostedCatalogError

    async def create_sibling(self, source: str | Path) -> Self:
        """Allocate a new canonical identity in the originating catalog and writer."""
        factory = self._creation_factory
        if factory is None or not factory.owns_persistent_sessions:
            raise CodingHostedCatalogError()
        scope = self._catalog_scope
        request = SessionCreateRequestV1(
            _HOSTED_IDENTITY.product_id, scope.fingerprint, token_hex(16),
            requested_continuity_id=token_hex(16), requested_scope=scope.discovery_scope,
        )
        identity = _HOSTED_IDENTITY.create_identity(request)
        intent = SessionCreateIntentV1(request, CODING_HOSTED_COMPATIBILITY_ID)
        metadata = {
            **(self._fork_header_metadata() or {}),
            **_HOSTED_IDENTITY.header_metadata(intent, scope, identity),
        }
        if isinstance(source, Path):
            operation = partial(
                factory.import_copy, source, session_dir=self.session_dir, cwd=self.cwd,
                binding_input=self._fork_binding_input(), conversation_id=identity,
                additional_header_metadata=metadata,
            )
        else:
            operation = partial(
                factory.fork, self._lifecycle_session, leaf_id=source,
                binding_input=self._fork_binding_input(), conversation_id=identity,
                additional_header_metadata=metadata,
            )
        return await type(self)._construct_product(factory, operation)


_CodingHostedCandidateBinding = (
    CodingHostedCandidateBindingV1[SessionManager]
    | CodingHostedHistoryCandidateBindingV1[SessionManager]
)


class CodingHostedSessionCatalogV1(
    _CodingHostedHistoryCatalog[
        _CanonicalTranscriptCandidate[_Record, _CodingHostedCandidateBinding],
        _CodingHostedCandidateBinding,
    ]
):
    """Canonical create/resume owner over exact injected transcript directories."""

    _legacy_transcript_factory = _HOSTED_FACTORY
    _legacy_transcript_type = _HostedTranscript
    _owned_transcript_type = _OwnedHostedTranscript
    _candidate_type = _CanonicalTranscriptCandidate
    _history_candidate_binding_type = CodingHostedHistoryCandidateBindingV1
    _writable_candidate_binding_type = CodingHostedCandidateBindingV1
    @staticmethod
    def _creation_plan(choice: str | None) -> CodingCompositionSetPlan:
        try:
            return resolve_coding_composition_set(DEFAULT_CODING_COMPOSITION_SET if choice is None else choice)
        except ValueError:
            raise CodingHostedCatalogError() from None

    def _product_header_metadata(self, choice: str | None) -> dict[str, JSONValue]:
        return composition_header_metadata(self._creation_plan(choice))

    def _matches_create_choice(self, header: ConversationHeader, choice: str | None) -> bool:
        try:
            pinned = read_coding_composition_provenance(header.metadata)
        except ValueError:
            return False
        if pinned is None:
            return choice is None
        plan = self._creation_plan(choice)
        return (pinned.set_id, pinned.plan_fingerprint) == (plan.set_id, plan.fingerprint)

    _candidate_name_excluded = staticmethod(is_goal_journal_filename)


class _NativeResumeCatalog(CodingHostedSessionCatalogV1):
    """One canonical owner for create, detached opens, and shutdown."""

    _open_candidates_as_history = True


__all__ = [
    "CODING_HOSTED_COMPATIBILITY_ID",
    "CodingHostedCandidateBindingV1",
    "CodingHostedCandidateValidatorV1",
    "CodingHostedCatalogError",
    "CodingHostedHistoryCandidateBindingV1",
    "CodingHostedResumeSourceV1",
    "CodingHostedScopeV1",
    "CodingHostedSessionCatalogV1",
]
